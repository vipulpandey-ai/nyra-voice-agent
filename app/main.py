"""Nyra - multilingual voice agent for loan partners.

FastAPI server that bridges the browser (mic/speaker over a WebSocket) to the
Gemini Live API, runs function calls against the CRM, enforces compliance
guardrails, and serves a live operations dashboard.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import time
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types

from . import guardrails, prompts, tools
from .crm import _ts, crm, now_ist

log = logging.getLogger("nyra")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

USE_VERTEX = os.getenv("USE_VERTEX", "auto").lower()
# (model, Vertex location) pairs tried in order. On the Gemini API (key) path the location is ignored.
_VERTEX_TARGETS = [("gemini-3.8-live", "global"), ("gemini-live-2.5-flash-native-audio", "global"),
                   ("gemini-live-2.5-flash-native-audio", "us-central1")]
_KEY_TARGETS = [("gemini-3.8-live", None), ("gemini-3.1-flash-live-preview", None),
                ("gemini-2.5-flash-native-audio-preview-12-2025", None)]
VOICE = os.getenv("VOICE_NAME", "Kore")
MAX_CONCURRENT = int(os.getenv("MAX_CONCURRENT_CALLS", "3"))
MAX_SECONDS = int(os.getenv("MAX_CALL_SECONDS", "300"))
DAILY_LIMIT = int(os.getenv("DAILY_CALL_LIMIT", "300"))

app = FastAPI(title="Nyra voice agent")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

_slots = asyncio.Semaphore(MAX_CONCURRENT)
_daily = {"date": None, "count": 0}
_clients: dict[str, genai.Client] = {}
_good_target: tuple[str, str | None] | None = None


def _api_key() -> str | None:
    return (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip() or None


def use_vertex() -> bool:
    """Vertex AI (billed to the Google Cloud account, no key) unless explicitly turned off."""
    if USE_VERTEX in ("true", "1", "yes"):
        return True
    if USE_VERTEX in ("false", "0", "no"):
        return False
    return not _api_key() or bool(os.getenv("K_SERVICE"))  # on Cloud Run prefer Vertex


def _project() -> str | None:
    p = os.getenv("GOOGLE_CLOUD_PROJECT")
    if p:
        return p
    try:
        import google.auth
        return google.auth.default()[1]
    except Exception:
        return None


def client(location: str | None = None) -> genai.Client:
    if use_vertex():
        loc = location or os.getenv("VERTEX_LOCATION", "global")
        if loc not in _clients:
            _clients[loc] = genai.Client(vertexai=True, project=_project(), location=loc)
        return _clients[loc]
    if "key" not in _clients:
        key = _api_key()
        if not key:
            raise RuntimeError("No GEMINI_API_KEY and Vertex AI disabled")
        _clients["key"] = genai.Client(api_key=key)
    return _clients["key"]


def live_targets() -> list[tuple[str, str | None]]:
    base = _VERTEX_TARGETS if use_vertex() else _KEY_TARGETS
    forced = os.getenv("LIVE_MODEL")
    if forced:
        base = [(forced, os.getenv("VERTEX_LOCATION", "global"))] + base
    if _good_target and _good_target in base:
        base = [_good_target] + [t for t in base if t != _good_target]
    return base


# Post-call summary model: tried in order until one works, then remembered.
_TEXT_TARGETS = ([(os.getenv("TEXT_MODEL"), os.getenv("VERTEX_LOCATION", "global"))] if os.getenv("TEXT_MODEL") else []) + [
    ("gemini-3.1-flash-lite", "global"), ("gemini-3.5-flash-lite", "global"), ("gemini-3.1-flash-lite-preview", "global"),
    ("gemini-2.5-flash", "global"), ("gemini-2.5-flash", "us-central1"), ("gemini-2.0-flash-001", "us-central1")]
_good_text: tuple[str, str] | None = None


# ----------------------------------------------------------------- pages/api
@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/dashboard")
async def dashboard():
    return FileResponse(STATIC / "dashboard.html")


@app.get("/api/health")
async def health():
    return {"ok": True, "backend": "vertex-ai" if use_vertex() else "gemini-api-key",
            "project": _project() if use_vertex() else None, "last_good_live_model": _good_target,
            "last_good_summary_model": _good_text}


@app.get("/api/scenarios")
async def scenarios():
    return [{"key": k, **v} for k, v in prompts.SCENARIOS.items()]


@app.get("/api/state")
async def state():
    return JSONResponse(crm.snapshot())


@app.post("/api/reset")
async def reset():
    crm.reset()
    return {"ok": True}


@app.get("/api/preflight/{scenario}")
async def preflight(scenario: str):
    sc = prompts.SCENARIOS.get(scenario)
    if not sc or sc["mode"] != "sales":
        return {"allowed": True, "checks": [], "warnings": []}
    return guardrails.preflight(crm.find_partner(sc["partner_id"]))


# ------------------------------------------------------------------ the call
def live_config(scenario: str) -> dict:
    sc = prompts.SCENARIOS[scenario]
    return {
        "response_modalities": ["AUDIO"],
        "system_instruction": prompts.system_instruction(scenario),
        "speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": VOICE}}},
        "input_audio_transcription": {},
        "output_audio_transcription": {},
        "tools": [{"function_declarations": tools.declarations(sc["mode"])}],
        "realtime_input_config": {
            "automatic_activity_detection": {
                "disabled": False,
                "start_of_speech_sensitivity": "START_SENSITIVITY_HIGH",
                "end_of_speech_sensitivity": "END_SENSITIVITY_LOW",
                "prefix_padding_ms": 40,
                "silence_duration_ms": 600,
            }
        },
    }


def _count_today() -> bool:
    today = now_ist().date()
    if _daily["date"] != today:
        _daily.update(date=today, count=0)
    if _daily["count"] >= DAILY_LIMIT:
        return False
    _daily["count"] += 1
    return True


async def summarise(call: dict) -> dict | None:
    text = "\n".join(f"{t['who']}: {t['text']}" for t in call["transcript"] if t["text"].strip())
    if not text:
        return None
    global _good_text
    targets = ([_good_text] if _good_text else []) + [t for t in _TEXT_TARGETS if t != _good_text]
    for model, loc in targets:
        try:
            resp = await asyncio.wait_for(client(loc).aio.models.generate_content(
                model=model, contents=prompts.SUMMARY_PROMPT.format(transcript=text[:20000]),
                config={"response_mime_type": "application/json", "temperature": 0.2}), timeout=25)
            _good_text = (model, loc)
            data = json.loads(resp.text)
            if isinstance(data, list):
                data = data[0] if data else {}
            return data
        except Exception as e:  # summary is best-effort; try the next model
            log.warning("summary failed with %s @ %s: %s", model, loc, str(e)[:160])
    return None


@app.websocket("/ws/call")
async def ws_call(ws: WebSocket):
    await ws.accept()
    scenario = ws.query_params.get("scenario", "onboarding_new")
    if scenario not in prompts.SCENARIOS:
        await ws.send_json({"type": "error", "text": "Unknown scenario"})
        await ws.close()
        return
    sc = prompts.SCENARIOS[scenario]

    async def send(ev: dict):
        try:
            await ws.send_json(ev)
        except Exception:
            pass

    if not use_vertex() and not _api_key():
        await send({"type": "error", "text": "Server has no Gemini credentials configured."})
        await ws.close()
        return

    call = {"call_id": crm.next_id("C"), "scenario": scenario, "mode": sc["mode"],
            "caller_name": sc.get("caller_name"), "partner_id": sc.get("partner_id"),
            "language_hint": sc.get("language_hint"), "started": _ts(), "t0": time.time(),
            "transcript": [], "guardrails": [], "ended": False, "converted": False, "handoff": False}

    # Compliance pre-flight for outbound sales calls
    if sc["mode"] == "sales":
        pf = guardrails.preflight(crm.find_partner(sc["partner_id"]))
        await send({"type": "preflight", **pf})
        if not pf["allowed"]:
            failed = "; ".join(c["detail"] for c in pf["checks"] if not c["ok"])
            g = {"time": _ts(), "type": "preflight_block", "call_id": call["call_id"],
                 "text": f"Outbound call to {sc['caller_name']} blocked: {failed}"}
            crm.guardrail_events.insert(0, g)
            crm.log("guardrail", g["text"], call["call_id"])
            call.update(ended=True, outcome="blocked_by_compliance", duration_sec=0)
            crm.calls.append(call)
            await send({"type": "blocked", "text": g["text"]})
            await ws.close()
            return

    if not _count_today():
        await send({"type": "error", "text": "Daily demo call limit reached. Please try again tomorrow."})
        await ws.close()
        return
    if _slots.locked():
        await send({"type": "error", "text": "All demo lines are busy. Please try again in a minute."})
        await ws.close()
        return

    async with _slots:
        crm.calls.append(call)
        crm.log("call", f"Call {call['call_id']} started: {sc['label']}", call["call_id"])
        global _good_target
        session_cm, model_used = None, None
        cfg = live_config(scenario)
        for m, loc in live_targets():
            try:
                session_cm = client(loc).aio.live.connect(model=m, config=cfg)
                session = await session_cm.__aenter__()
                model_used = f"{m}" + (f" (Vertex AI, {loc})" if use_vertex() else "")
                _good_target = (m, loc)
                break
            except Exception as e:
                log.warning("connect failed for %s @ %s: %s", m, loc, e)
                session_cm = None
        if not session_cm:
            await send({"type": "error", "text": "Could not connect to the Gemini Live API."})
            call.update(ended=True, outcome="connect_failed", duration_sec=0)
            await ws.close()
            return

        await send({"type": "status", "text": "connected", "model": model_used, "call_id": call["call_id"]})
        state = {"user": "", "agent": "", "agent_turns": 0, "disclosure_checked": False}

        def flush(who: str, interrupted: bool = False):
            key = "user" if who == "Caller" else "agent"
            txt = state[key].strip()
            state[key] = ""
            if txt:
                call["transcript"].append({"who": who, "text": txt, "interrupted": interrupted})
            return txt

        async def guard_user(text: str):
            if guardrails.detect_opt_out(text) and sc["mode"] == "sales":
                g = {"time": _ts(), "type": "opt_out_detected", "call_id": call["call_id"],
                     "text": "Caller asked not to be called - Nyra must record opt-out"}
                crm.guardrail_events.insert(0, g)
                await send({"type": "guardrail", "text": g["text"]})

        async def guard_agent(text: str):
            hits = guardrails.scan_agent_speech(text)
            # Never re-check the reply that answers our own correction, and cap corrections per call,
            # so a borderline phrase can't trap Nyra in a correction loop.
            if state.get("just_corrected"):
                state["just_corrected"] = False
                hits = []
            if hits and state.get("corrections", 0) >= 2:
                hits = []
            if hits:
                state["corrections"] = state.get("corrections", 0) + 1
                state["just_corrected"] = True
                g = {"time": _ts(), "type": "forbidden_phrase", "call_id": call["call_id"],
                     "text": f"Blocked claim detected ({', '.join(hits)}): \"{text[:120]}\" - correction issued"}
                crm.guardrail_events.insert(0, g)
                crm.log("guardrail", g["text"], call["call_id"])
                call["guardrails"].append(g)
                await send({"type": "guardrail", "text": g["text"]})
                await session.send_client_content(turns={"role": "user", "parts": [{"text": (
                    "[COMPLIANCE MONITOR - not the caller] Your last sentence sounded like "
                    f"{', '.join(hits)}. Immediately correct yourself to the caller, in their language: approval, "
                    "rate and timeline are decided only by the lender and nobody can guarantee them. Then continue.")}]},
                    turn_complete=True)
            if guardrails.claimed_send(text) and not call.get("wa_sent") and not call.get("request_docs_done") \
                    and state.get("action_checks", 0) < 2:
                state["action_checks"] = state.get("action_checks", 0) + 1
                state["just_corrected"] = True
                g = {"time": _ts(), "type": "action_check", "call_id": call["call_id"],
                     "text": "Nyra said she sent a message but no WhatsApp tool ran - forced the real action"}
                crm.guardrail_events.insert(0, g)
                await send({"type": "guardrail", "text": g["text"]})
                await session.send_client_content(turns={"role": "user", "parts": [{"text": (
                    "[SYSTEM CHECK - not the caller] You told the caller you sent something, but you did not call "
                    "send_whatsapp. Call the right tools now (create_prospect_lead first if this is a new prospect, "
                    "then send_whatsapp). Do not mention this check to the caller.")}]}, turn_complete=True)
            if sc["mode"] == "sales" and not state["disclosure_checked"]:
                state["disclosure_checked"] = True
                ok = guardrails.has_disclosure(text)
                g = {"time": _ts(), "type": "disclosure_ok" if ok else "disclosure_missing",
                     "call_id": call["call_id"],
                     "text": "AI + recording disclosure given in opening" if ok
                     else "Opening missed AI/recording disclosure - reminder issued"}
                if not ok:
                    crm.guardrail_events.insert(0, g)
                    await session.send_client_content(turns={"role": "user", "parts": [{"text": (
                        "[COMPLIANCE MONITOR - not the caller] You did not clearly say you are an AI assistant and "
                        "that the call is recorded. Say it now, briefly, in the caller's language.")}]},
                        turn_complete=True)
                await send({"type": "guardrail" if not ok else "compliance_ok", "text": g["text"]})

        async def from_browser():
            while True:
                msg = await ws.receive()
                if msg.get("type") == "websocket.disconnect":
                    return
                if msg.get("bytes"):
                    await session.send_realtime_input(
                        audio=types.Blob(data=msg["bytes"], mime_type="audio/pcm;rate=16000"))
                elif msg.get("text"):
                    data = json.loads(msg["text"])
                    if data.get("type") == "end":
                        return
                    if data.get("type") == "text" and data.get("text"):
                        call["transcript"].append({"who": "Caller", "text": data["text"][:500], "interrupted": False})
                        await session.send_realtime_input(text=data["text"][:500])

        async def from_gemini():
            await session.send_client_content(
                turns={"role": "user", "parts": [{"text": prompts.kickoff_text(scenario)}]}, turn_complete=True)
            while True:
                async for msg in session.receive():
                    if msg.go_away:
                        await send({"type": "status", "text": "session ending soon"})
                    if msg.tool_call:
                        replies = []
                        for fc in msg.tool_call.function_calls:
                            args = dict(fc.args or {})
                            await send({"type": "tool", "name": fc.name, "args": args})
                            try:
                                result, evs = tools.execute(crm, call, fc.name, args)
                            except Exception as e:  # never crash the call on a tool bug
                                log.exception("tool %s failed", fc.name)
                                result, evs = {"error": str(e)}, []
                            for e in evs:
                                await send(e)
                            replies.append(types.FunctionResponse(id=fc.id, name=fc.name, response=result))
                        await session.send_tool_response(function_responses=replies)
                        continue
                    content = msg.server_content
                    if not content:
                        continue
                    if content.input_transcription and content.input_transcription.text:
                        state["user"] += content.input_transcription.text
                        await send({"type": "transcript", "who": "Caller",
                                    "text": content.input_transcription.text})
                    if content.output_transcription and content.output_transcription.text:
                        if state["user"].strip():
                            await guard_user(flush("Caller"))
                        state["agent"] += content.output_transcription.text
                        await send({"type": "transcript", "who": "Nyra",
                                    "text": content.output_transcription.text})
                    if content.model_turn:
                        for part in content.model_turn.parts or []:
                            if part.inline_data and part.inline_data.data:
                                await ws.send_bytes(part.inline_data.data)
                    if content.interrupted:
                        flush("Nyra", interrupted=True)
                        await send({"type": "interrupted"})
                    if content.turn_complete:
                        if state["user"].strip():
                            await guard_user(flush("Caller"))
                        said = flush("Nyra")
                        await send({"type": "turn_complete"})
                        if said:
                            await guard_agent(said)

        tasks = [asyncio.create_task(from_browser()), asyncio.create_task(from_gemini())]
        try:
            done, pending = await asyncio.wait(tasks, timeout=MAX_SECONDS, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                if t.exception() and not isinstance(t.exception(), WebSocketDisconnect):
                    log.warning("call task ended with error: %s", t.exception())
                    await send({"type": "error", "text": f"Call ended: {t.exception()}"})
            if not done:
                await send({"type": "status", "text": f"Demo calls are limited to {MAX_SECONDS // 60} minutes."})
        finally:
            for t in tasks:
                t.cancel()
            try:
                await session_cm.__aexit__(None, None, None)
            except Exception:
                pass
            flush("Caller")
            flush("Nyra")
            call["ended"] = True
            call["duration_sec"] = round(time.time() - call["t0"])
            await send({"type": "status", "text": "Call ended. Generating summary..."})
            call["summary"] = await summarise(call)
            if call["summary"]:
                await send({"type": "summary", "summary": call["summary"], "call": {
                    k: call.get(k) for k in ("call_id", "mode", "duration_sec", "outcome", "converted", "handoff")}})
            crm.log("call", f"Call {call['call_id']} ended ({call['duration_sec']}s)", call["call_id"])
            try:
                await ws.close()
            except Exception:
                pass
