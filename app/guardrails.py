"""Compliance guardrails for Nyra.

1. Pre-flight checks before any outbound sales call (consent, DND, opt-out,
   calling window).
2. A live monitor over Nyra's own speech (output transcription) that catches
   forbidden commitments such as guaranteed approval, and over the caller's
   speech for opt-out requests.
3. A disclosure check: the first outbound turn must say Nyra is an AI agent and
   that the call is recorded.
"""
from __future__ import annotations

import os
import re

from .crm import now_ist

# Phrases Nyra must never say. Romanised Hindi/Marathi/Gujarati plus native scripts.
FORBIDDEN = [
    (r"guarant(ee|eed)", "Approval/rate guarantee"),
    (r"गारंटी|ગેરંટી|ग्यारंटी", "Approval/rate guarantee"),
    (r"100\s?%\s*(approv|pakka|sure)", "100% approval claim"),
    (r"pakka\s+(approv|ho\s+jayega|milega)", "Certain approval claim"),
    (r"zaroor\s+(approv|milega|ho\s+jayega)", "Certain approval claim"),
    (r"definitely\s+(get\s+)?(approv|sanction)", "Certain approval claim"),
    (r"(lowest|sabse\s+kam)\s+(interest\s+)?rate", "Rate promise"),
    (r"no\s+(credit|cibil)\s+check", "Misleading credit-check claim"),
]

# Negation words in English, romanised Hindi/Marathi/Gujarati/Bengali and native scripts. A sentence that
# says "we do NOT guarantee approval" is the correct answer and must not be flagged.
NEGATION = (r"(\bno one\b|\bnobody\b|\bcannot\b|can'?t|\bcan not\b|\bnot\b|\bnever\b|\bno\b|don'?t|"
            r"\bnahi\b|\bnahin\b|\bnai\b|\bnathi\b|\bna\b|\bnaa\b|\bnaka\b|\bnako\b|\bnaahi\b|\bnei\b|"
            r"\bkoi bhi\b|\bkoni\b|\bkoi\b|नहीं|नही|नाही|नको|કોઈ|નથી|ના|ન |নেই|না)")

OPT_OUT = [
    r"(don'?t|do not|never)\s+call", r"call\s+mat\s+kar", r"phone\s+mat\s+kar", r"band\s+karo",
    r"remove\s+my\s+number", r"not\s+interested.*(call|again)", r"फोन\s+मत", r"कॉल\s+मत",
    r"करू\s+नका", r"karu\s+naka", r"ફોન\s+ના\s+કરો",
]

DISCLOSURE_HINTS = [r"\bai\b", r"a\.i\.", r"artificial", r"एआई", r"ए\.आई", r"એઆઈ", r"virtual assistant", r"digital assistant"]


def _window() -> tuple[int, int]:
    raw = os.getenv("CALL_WINDOW", "10:00-19:00")
    try:
        a, b = raw.split("-")
        ah, am = (int(x) for x in a.split(":"))
        bh, bm = (int(x) for x in b.split(":"))
        return ah * 60 + am, bh * 60 + bm
    except Exception:
        return 600, 1140


def preflight(partner: dict | None) -> dict:
    """Return {'allowed': bool, 'checks': [...], 'warnings': [...]}."""
    demo = os.getenv("DEMO_MODE", "true").lower() == "true"
    checks, warnings, allowed = [], [], True
    if not partner:
        return {"allowed": False, "checks": [{"rule": "Partner record", "ok": False,
                                               "detail": "Unknown partner"}], "warnings": []}

    def add(rule, ok, detail):
        nonlocal allowed
        checks.append({"rule": rule, "ok": ok, "detail": detail})
        if not ok:
            allowed = False

    add("Call consent on record", bool(partner.get("consent_calls")),
        "Consent captured at onboarding" if partner.get("consent_calls") else "No consent for promotional calls")
    add("Not on DND registry", not partner.get("dnd"),
        "Number clear" if not partner.get("dnd") else "Number is on the DND registry")
    add("Not opted out", not partner.get("opted_out"),
        "No opt-out" if not partner.get("opted_out") else "Partner asked not to be called")

    start, end = _window()
    t = now_ist()
    mins = t.hour * 60 + t.minute
    in_window = start <= mins <= end
    label = f"{start // 60:02d}:{start % 60:02d}-{end // 60:02d}:{end % 60:02d} IST"
    if in_window:
        checks.append({"rule": "Calling hours", "ok": True, "detail": f"Now {t:%H:%M}, inside {label}"})
    elif demo:
        checks.append({"rule": "Calling hours", "ok": True,
                       "detail": f"Now {t:%H:%M}, outside {label} - allowed only because demo mode is on"})
        warnings.append("Outside calling hours: in production this call would be queued for the next window.")
    else:
        add("Calling hours", False, f"Now {t:%H:%M}, outside {label}; call queued for next window")
    return {"allowed": allowed, "checks": checks, "warnings": warnings}


def scan_agent_speech(text: str) -> list[str]:
    low = text.lower()
    hits = []
    for pat, label in FORBIDDEN:
        if re.search(pat, low):
            # Allow the correct statement "nobody can guarantee approval".
            if label.startswith("Approval") and re.search(NEGATION, low):
                continue
            hits.append(label)
    return sorted(set(hits))


def detect_opt_out(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in OPT_OUT)


def has_disclosure(text: str) -> bool:
    low = text.lower()
    recorded = any(w in low for w in ("record", "रिकॉर्ड", "रेकॉर्ड", "રેકોર્ડ"))
    ai = any(re.search(p, low) for p in DISCLOSURE_HINTS)
    return ai and recorded


# Nyra must never claim an action she did not perform with a tool.
# Past-tense "I have sent" forms only; offers ("shall I send?", "I can send") are not claims.
CLAIMED_SEND = (r"(\bsent\b|have sent|i've sent|bhej (di|diya|diye|chuk)|भेज (दी|दिया|दिए|चुक)|"
                r"mokli (didh|chhe|che|aapi|di\b)|mokalyo|मोकली (दी|छे)|મોકલી (દીધ|છે|આપી)|મોકલ્યો|મોકલ્યા|"
                r"pathavl|pathavle|पाठवल|पाठवले|pathiyechi|পাঠিয়েছি|পাঠালাম)")
SEND_OBJECT = r"(link|guide|लिंक|લિંક|লিংক|brochure|statement|ब्रोशर|गाइड|ગાઇડ)"
NOT_A_CLAIM = (r"(\?|\bcan\b|\bcould\b|\bshall\b|\bshould\b|\bwill\b|sakt|sakun|shak|shaku|"
               r"सकत|सकूं|શક|शक|पाठवू|पाठवते|bhejun|bhejti|bhejungi|mokalu|મોકલું|મોકલીશ)")


def claimed_send(text: str) -> bool:
    for sentence in re.split(r"(?<=[.!?।])\s+", text):
        low = sentence.lower()
        if re.search(CLAIMED_SEND, low) and re.search(SEND_OBJECT, low) and not re.search(NOT_A_CLAIM, low):
            return True
    return False
