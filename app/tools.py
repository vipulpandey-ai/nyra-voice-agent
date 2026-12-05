"""Function-calling tools Nyra can use during a live call, and their
implementations against the mock CRM. Each call mode gets only the tools it
needs (onboarding, service, sales)."""
from __future__ import annotations

from typing import Any

from . import knowledge
from .crm import CRM, _ts


def _obj(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "OBJECT", "properties": props, "required": required or []}


S = lambda d: {"type": "STRING", "description": d}  # noqa: E731
B = lambda d: {"type": "BOOLEAN", "description": d}  # noqa: E731
I = lambda d: {"type": "INTEGER", "description": d}  # noqa: E731
E = lambda d, vals: {"type": "STRING", "description": d, "enum": vals}  # noqa: E731

WA_TEMPLATES = ["signup_link", "udyam_guide", "document_upload_link", "payout_statement",
                "callback_confirmation", "product_brochure"]

DECL: dict[str, dict] = {
    "get_policy_answer": {
        "name": "get_policy_answer",
        "description": "Look up the knowledge base before answering any question about the platform (registration, "
                       "products, payouts, approvals) or about lending in India in general: loan types, indicative "
                       "interest-rate ranges, documents, loan process, eligibility, credit score, EMI, charges and "
                       "prepayment, RBI digital lending rules, DSA conduct and fraud red flags. Never answer these "
                       "from memory. You may call it more than once for different topics.",
        "parameters": _obj({"topic": E("Policy topic", list(knowledge.KB.keys()))}, ["topic"]),
    },
    "lookup_partner": {
        "name": "lookup_partner",
        "description": "Find an existing partner by partner ID or phone number.",
        "parameters": _obj({"partner_id": S("Partner ID like P1001"), "phone": S("Phone number")}),
    },
    "create_prospect_lead": {
        "name": "create_prospect_lead",
        "description": "Create a new prospect (potential partner) in the CRM after qualifying them.",
        "parameters": _obj({
            "name": S("Prospect's name"),
            "city": S("City"),
            "language": S("Language the prospect is most comfortable in"),
            "currently_doing_loans": B("Already sourcing loans for banks/NBFCs"),
            "does_referral_business": B("Not a loan agent but can refer customers (e.g. CA, insurance agent)"),
            "has_business_registration": B("Has a business registration proof showing financial activity"),
            "monthly_files_estimate": I("Approximate loan files per month, if known"),
            "grade": E("HOT = interested and already doing loans; WARM = interested, referral business or "
                       "not yet doing loans; COLD = not interested now", ["HOT", "WARM", "COLD"]),
            "notes": S("Short notes: products, objections, next step"),
        }, ["name", "city", "language", "grade"]),
    },
    "send_whatsapp": {
        "name": "send_whatsapp",
        "description": "Send an approved WhatsApp template message to the caller in their language.",
        "parameters": _obj({
            "template": E("Template to send", WA_TEMPLATES),
            "language": S("Language for the message"),
            "recipient_name": S("Recipient's name"),
            "context": S("Optional extra detail, e.g. which documents or which file"),
        }, ["template", "language"]),
    },
    "get_file_status": {
        "name": "get_file_status",
        "description": "Get the live status of a partner's loan files, optionally filtered by customer name or file ID.",
        "parameters": _obj({"partner_id": S("Partner ID"), "customer_name": S("Customer name"),
                            "file_id": S("File ID like F50211")}, ["partner_id"]),
    },
    "request_documents": {
        "name": "request_documents",
        "description": "Send the partner a WhatsApp upload link for pending documents of a file and log the request.",
        "parameters": _obj({"file_id": S("File ID"), "language": S("Language for the message")}, ["file_id"]),
    },
    "get_payout_status": {
        "name": "get_payout_status",
        "description": "Get the partner's latest payout statement and release timeline.",
        "parameters": _obj({"partner_id": S("Partner ID")}, ["partner_id"]),
    },
    "raise_ticket": {
        "name": "raise_ticket",
        "description": "Raise a support ticket for an issue Nyra cannot resolve on the call.",
        "parameters": _obj({"category": E("Category", ["file_query", "payout", "dashboard_access", "other"]),
                            "description": S("What the issue is"), "partner_id": S("Partner ID")},
                           ["category", "description"]),
    },
    "handoff_to_rm": {
        "name": "handoff_to_rm",
        "description": "Hand the caller to a human RM. Use when the caller is upset, asks for a human, asks for a "
                       "policy deviation/exception, or anything needs approval. Include a crisp summary.",
        "parameters": _obj({"reason": E("Reason", ["caller_request", "frustrated_caller", "policy_deviation",
                                                    "complex_case", "hot_lead"]),
                            "summary": S("2-3 line summary for the RM"),
                            "language": S("Caller's language"),
                            "partner_or_prospect": S("Name or ID")}, ["reason", "summary"]),
    },
    "log_call_outcome": {
        "name": "log_call_outcome",
        "description": "Log the outcome of an outbound sales call. Call this once before ending every sales call.",
        "parameters": _obj({
            "partner_id": S("Partner ID"),
            "outcome": E("Outcome", ["lead_shared", "meeting_booked", "will_log_files_this_week",
                                     "callback_requested", "not_interested", "opted_out"]),
            "objection": S("Main objection raised, if any"),
            "product_pitched": S("Product or campaign pitched"),
        }, ["partner_id", "outcome"]),
    },
    "schedule_callback": {
        "name": "schedule_callback",
        "description": "Schedule a callback from the RM at the time the partner prefers.",
        "parameters": _obj({"partner_id": S("Partner ID"), "when": S("Preferred time in the caller's words")},
                           ["partner_id", "when"]),
    },
    "record_opt_out": {
        "name": "record_opt_out",
        "description": "Record that the partner does not want promotional calls. Must be called immediately if "
                       "the partner asks not to be called.",
        "parameters": _obj({"partner_id": S("Partner ID")}, ["partner_id"]),
    },
}

MODE_TOOLS = {
    "onboarding": ["get_policy_answer", "create_prospect_lead", "send_whatsapp", "handoff_to_rm"],
    "service": ["get_policy_answer", "lookup_partner", "get_file_status", "request_documents",
                "get_payout_status", "send_whatsapp", "raise_ticket", "handoff_to_rm"],
    "sales": ["get_policy_answer", "lookup_partner", "log_call_outcome", "schedule_callback",
              "record_opt_out", "send_whatsapp", "handoff_to_rm"],
}

CONVERTED = {"lead_shared", "meeting_booked", "will_log_files_this_week"}

WA_TEXT = {
    "signup_link": "Here is your partner sign-up link: https://partners.example.com/join . It takes about 10 minutes.",
    "udyam_guide": "How to get a free Udyam registration (choose NIC code 64 - financial services): https://udyamregistration.gov.in",
    "document_upload_link": "Please upload the pending documents here: https://partners.example.com/upload",
    "payout_statement": "Your payout statement is ready on the partner dashboard. Raise your invoice after the 20th.",
    "callback_confirmation": "Your callback is confirmed. Your RM will call you at the time you chose.",
    "product_brochure": "This month's partner offer and product brochure: https://partners.example.com/offers",
}


def declarations(mode: str) -> list[dict]:
    return [DECL[n] for n in MODE_TOOLS[mode]]


def execute(crm: CRM, call: dict, name: str, args: dict[str, Any]) -> tuple[dict, list[dict]]:
    """Run a tool. Returns (result_for_model, ui_events)."""
    cid = call["call_id"]
    ev: list[dict] = []
    if name not in MODE_TOOLS.get(call["mode"], []):
        return {"error": f"Tool {name} is not available in this call."}, ev

    if name == "get_policy_answer":
        return {"policy": knowledge.lookup(args.get("topic", ""))}, ev

    if name == "lookup_partner":
        p = crm.find_partner(args.get("partner_id"), args.get("phone"))
        if not p:
            return {"found": False}, ev
        safe = {k: p[k] for k in ("partner_id", "name", "city", "language", "status", "rm")}
        return {"found": True, "partner": safe}, ev

    if name == "create_prospect_lead":
        pid = crm.next_id("PR")
        rec = {"prospect_id": pid, "created": _ts(), "owner": "Nyra", "call_id": cid, **args}
        lang = (args.get("language") or "").lower()
        rec["routing"] = ("Nyra completes onboarding (no RM speaks this language)"
                          if lang in ("gujarati", "marathi") else "Assign to RM after sign-up")
        crm.prospects.insert(0, rec)
        ev.append({"type": "crm", "text": f"New prospect {pid}: {args.get('name')} ({args.get('city')}) - "
                                          f"{args.get('grade')} - {args.get('language')}", "record": rec})
        crm.log("crm", f"Prospect {pid} created: {args.get('name')}, {args.get('grade')}", cid)
        return {"created": True, "prospect_id": pid, "routing": rec["routing"]}, ev

    if name == "send_whatsapp":
        t = args.get("template")
        sent = call.setdefault("wa_sent", [])
        if t in sent:  # avoid spamming the partner with the same message twice in one call
            return {"sent": True, "template": t, "note": "Already sent earlier in this call; do not resend."}, ev
        sent.append(t)
        msg = {"time": _ts(), "to": args.get("recipient_name") or call.get("caller_name") or "Caller",
               "template": t, "language": args.get("language", ""), "text": WA_TEXT.get(t, t),
               "context": args.get("context"), "call_id": cid}
        crm.whatsapp.insert(0, msg)
        ev.append({"type": "whatsapp", "message": msg})
        crm.log("whatsapp", f"WhatsApp '{t}' sent to {msg['to']}", cid)
        return {"sent": True, "template": t}, ev

    if name == "get_file_status":
        pid = args.get("partner_id")
        files = [f for f in crm.files.values() if f["partner_id"] == pid]
        if args.get("file_id"):
            files = [f for f in files if f["file_id"].lower() == args["file_id"].lower()]
        if args.get("customer_name"):
            q = args["customer_name"].lower().split()[0]
            files = [f for f in files if q in f["customer"].lower()] or files
        ev.append({"type": "crm", "text": f"Fetched {len(files)} file(s) for {pid}"})
        return {"files": files}, ev

    if name == "request_documents":
        f = crm.files.get((args.get("file_id") or "").upper())
        if not f:
            return {"error": "File not found"}, ev
        msg = {"time": _ts(), "to": crm.partners.get(f["partner_id"], {}).get("name", "Partner"),
               "template": "document_upload_link", "language": args.get("language", ""),
               "text": WA_TEXT["document_upload_link"], "context": ", ".join(f["pending_documents"]) +
               f" for {f['customer']} ({f['file_id']})", "call_id": cid}
        crm.whatsapp.insert(0, msg)
        call["request_docs_done"] = True
        f["stage"] = "Documents requested from partner"
        f["updated"] = "just now"
        ev += [{"type": "whatsapp", "message": msg},
               {"type": "crm", "text": f"File {f['file_id']}: documents requested"}]
        crm.log("crm", f"Docs requested on {f['file_id']}", cid)
        return {"sent": True, "documents": f["pending_documents"]}, ev

    if name == "get_payout_status":
        p = crm.payouts.get(args.get("partner_id"))
        return ({"payout": p} if p else {"payout": None, "note": "No payout this cycle"}), ev

    if name == "raise_ticket":
        tid = crm.next_id("T")
        rec = {"ticket_id": tid, "created": _ts(), "call_id": cid, **args}
        crm.tickets.insert(0, rec)
        ev.append({"type": "crm", "text": f"Ticket {tid} raised: {args.get('category')}"})
        crm.log("ticket", f"Ticket {tid}: {args.get('description', '')[:60]}", cid)
        return {"ticket_id": tid}, ev

    if name == "handoff_to_rm":
        rec = {"time": _ts(), "call_id": cid, **args}
        crm.handoffs.insert(0, rec)
        call["handoff"] = True
        ev.append({"type": "handoff", "text": f"Handed to RM - {args.get('reason')}", "record": rec})
        crm.log("handoff", f"RM handoff ({args.get('reason')}): {args.get('summary', '')[:80]}", cid)
        return {"handed_off": True, "message": "RM notified with your summary; tell the caller an RM will call "
                                               "back within 30 minutes."}, ev

    if name == "log_call_outcome":
        rec = {"time": _ts(), "call_id": cid, **args}
        crm.outcomes.insert(0, rec)
        call["outcome"] = args.get("outcome")
        call["converted"] = args.get("outcome") in CONVERTED
        ev.append({"type": "crm", "text": f"Outcome logged: {args.get('outcome')}"})
        crm.log("outcome", f"{args.get('partner_id')}: {args.get('outcome')}", cid)
        return {"logged": True}, ev

    if name == "schedule_callback":
        ev.append({"type": "crm", "text": f"Callback scheduled for {args.get('when')}"})
        crm.log("crm", f"Callback for {args.get('partner_id')}: {args.get('when')}", cid)
        return {"scheduled": True}, ev

    if name == "record_opt_out":
        p = crm.partners.get(args.get("partner_id"))
        if p:
            p["opted_out"] = True
        call["outcome"] = "opted_out"
        ev.append({"type": "guardrail", "text": "Opt-out recorded: number removed from all sales campaigns"})
        crm.log("guardrail", f"Opt-out recorded for {args.get('partner_id')}", cid)
        return {"recorded": True, "message": "Apologise, confirm they will not get promotional calls, and end politely."}, ev

    return {"error": "unknown tool"}, ev
