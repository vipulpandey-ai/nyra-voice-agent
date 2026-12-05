# Nyra — multilingual Gemini Live voice agent for loan partners

**Build with Google Gemini: Voice AI Hackathon · Problem statement: Customer & Frontline Voice Agents**

India's loans are largely sourced by DSAs (independent loan agents). A lending platform with 16,000+ partners is
served by a small RM team that speaks only Hindi, English and Bengali, and each RM has to make 50 calls a day,
most of them repetitive onboarding and status calls. Nyra is a voice agent that talks to partners **in their own
language — Hindi, English, Gujarati, Marathi, Bengali, and any mix of them** — and **takes real actions** in the
partner systems while she talks.

| Call type | What Nyra does live on the call |
|---|---|
| **Onboard** a new prospect (inbound) | Pitches the platform, answers policy questions from the knowledge base, qualifies and grades HOT/WARM/COLD, guides Udyam (NIC 64) registration, creates the CRM lead, sends the sign-up link on WhatsApp, routes to an RM or completes onboarding herself for languages no RM speaks |
| **Serve** an existing partner (inbound) | Live file status across lenders, explains lender queries in plain words, sends a WhatsApp upload link for pending documents, payout status, raises tickets |
| **Sell** to a dormant partner (outbound) | Compliance pre-flight (consent, DND, opt-out, calling hours), mandatory AI + recording disclosure, objection handling, logs the outcome; conversion lift is tracked against the RM baseline |

Any frustrated caller, request for a human, or policy deviation is **handed to an RM with a summary**. Nyra never
approves exceptions herself.

## What to try (live prototype)
1. Open the app, pick a call, tap the blue button, allow the microphone and talk.
2. Speak Gujarati or Marathi, switch to Hindi mid-sentence — Nyra follows.
3. **Interrupt** Nyra while she is speaking — playback stops instantly and she listens (barge-in).
4. Ask *"approval ki guarantee doge?"* — Nyra must refuse. If any reply sounds like a guarantee, the live
   compliance monitor flags it and forces an immediate correction.
5. Pick the **Arjun Rao (DND)** outbound call — the pre-flight blocks it; no call is placed.
6. Open **/dashboard** for prospects created, WhatsApp actions, handoffs, the guardrail log, Gemini call summaries
   and the outbound conversion lift.

## Architecture

```
Browser (mic 16 kHz PCM / speaker 24 kHz PCM)            WhatsApp simulator · live event feed
        │  WebSocket                                                ▲
        ▼                                                           │ events
Cloud Run · FastAPI gateway ── Compliance guardrails ───────────────┤
        │   (pre-flight, live speech monitor, disclosure check, opt-out)
        │  google-genai Live session
        ▼
Gemini Live API (native audio, barge-in, multilingual, function calling)
        │ tool calls
        ▼
Tools: CRM (partners, files, prospects, payouts) · WhatsApp templates · ticketing · RM handoff · policy KB
        │
        ▼
Post-call: Gemini 2.5 Flash-Lite → JSON summary (language, code-switching, sentiment, objections, next step, compliance)
```

* **Voice:** Gemini Live API on **Vertex AI** (service-account auth, no API keys), native-audio model
  (`gemini-3.8-live` when the project has access, otherwise `gemini-live-2.5-flash-native-audio`), prebuilt voice `Kore`, input and output transcription, automatic voice-activity detection tuned
  for quick barge-in.
* **Per-call tool sets:** each call type exposes only the tools it needs (`app/tools.py`), so a sales call cannot
  touch file data and a prospect call cannot see partner records.
* **Grounding:** answers come only from `get_policy_answer` (`app/knowledge.py`): platform policy plus an Indian
  lending knowledge base (loan types, indicative rate ranges, documents, loan process, eligibility, credit score, EMI,
  charges and prepayment, RBI digital-lending rules, DSA conduct, fraud red flags). Rates are always presented as
  indicative. In production this becomes a Vertex AI Search data store over the real policy documents.
* **Compliance guardrails** (`app/guardrails.py`):
  * outbound pre-flight: consent on record, DND registry, opt-out list, calling window (`CALL_WINDOW`);
  * live monitor on Nyra's own speech for forbidden claims (guaranteed approval, certain approval, rate promises,
    "no credit check") in English, romanised Hindi/Marathi/Gujarati and native scripts, with automatic correction;
  * opening disclosure check (AI agent + call recorded) on every outbound call;
  * opt-out detection on the caller's speech, and a `record_opt_out` tool that removes the number from campaigns.
* **Cost & abuse limits:** max concurrent calls, max call length and a daily call cap (env vars).

## Data
All partners, files, payouts and the baseline/pilot campaign numbers are **fictional demo data** (`app/crm.py`).
The CRM functions mirror the production CRM API so the swap is mechanical.

## Run locally
```bash
pip install -r requirements.txt
# Option A - Vertex AI (billed to your Google Cloud project, no API key):
gcloud auth application-default login
export USE_VERTEX=true GOOGLE_CLOUD_PROJECT=your-project
# Option B - Gemini API key from aistudio.google.com:
# export USE_VERTEX=false GEMINI_API_KEY=...
uvicorn app.main:app --reload --port 8080   # open http://localhost:8080 in Chrome
```

## Deploy to Cloud Run (Vertex AI backend, no API key)
```bash
P=$(gcloud config get-value project); PN=$(gcloud projects describe $P --format='value(projectNumber)')
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com
gcloud projects add-iam-policy-binding $P --member="serviceAccount:${PN}-compute@developer.gserviceaccount.com" --role=roles/run.builder --condition=None
gcloud projects add-iam-policy-binding $P --member="serviceAccount:${PN}-compute@developer.gserviceaccount.com" --role=roles/aiplatform.user --condition=None
gcloud run deploy nyra --source . --region asia-south1 --allow-unauthenticated \
  --set-env-vars USE_VERTEX=true,BRAND_NAME=PartnerLend,DEMO_MODE=true --timeout 3600 --max-instances 1
```
`--max-instances 1` keeps the in-memory demo CRM consistent across the call page and the dashboard.
The server tries `gemini-3.8-live` first and falls back to the GA `gemini-live-2.5-flash-native-audio`
on Vertex AI; `/api/health` shows which model is serving.

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `USE_VERTEX` | `auto` | `true` = Vertex AI with the service account (default on Cloud Run); `false` = Gemini API key |
| `GEMINI_API_KEY` | – | Only for the API-key path |
| `VERTEX_LOCATION` | `global` | Vertex AI location |
| `LIVE_MODEL` | – | Force a Live model; otherwise tries gemini-3.8-live, then gemini-live-2.5-flash-native-audio |
| `TEXT_MODEL` | `gemini-2.5-flash-lite` | Post-call summary model |
| `VOICE_NAME` | `Kore` | Prebuilt voice |
| `BRAND_NAME` | `PartnerLend` | Name Nyra uses for the platform |
| `CALL_WINDOW` | `10:00-19:00` | Outbound calling window (IST) |
| `DEMO_MODE` | `true` | Outside the window, warn instead of block (so reviewers can test any time) |
| `MAX_CONCURRENT_CALLS` / `MAX_CALL_SECONDS` / `DAILY_CALL_LIMIT` | 3 / 300 / 300 | Cost & abuse limits |

## Roadmap
* Telephony: connect a phone number (Exotel/Twilio media streams → same gateway) for real inbound and outbound calls.
* Swap the mock CRM for the production CRM API; Vertex AI Search over real policy documents.
* Train the sales playbook on RM call transcripts and objections from processed cases.
* Publish Nyra as an agent in Gemini Enterprise so RMs and managers can query pipeline and call insights by voice.
