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
                "callback_confirmation", "product_brochure", "document_checklist"]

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
        "description": "LAST RESORT. Hand the caller to a human RM ONLY if (a) the caller explicitly asks for a human, "
                       "(b) the caller is angry after you tried to help, or (c) they ask for a policy exception, special "
                       "rate or approval promise. NEVER use it just because someone is interested in a loan or asks a "
                       "product question: handle those yourself with check_indicative_eligibility and "
                       "create_customer_lead.",
        "parameters": _obj({"reason": E("Reason", ["caller_request", "frustrated_caller", "policy_deviation",
                                                    "complex_case", "hot_lead"]),
                            "summary": S("2-3 line summary for the RM"),
                            "language": S("Caller's language"),
                            "partner_or_prospect": S("Name or ID")}, ["reason", "summary"]),
    },
    "check_indicative_eligibility": {
        "name": "check_indicative_eligibility",
        "description": "Work out an INDICATIVE eligible loan amount, EMI capacity, rate range and tenure for a loan "
                       "enquiry once you know the product, monthly income, employment type and existing EMIs. Use it "
                       "whenever someone shows interest in a loan, for themselves or for their customer.",
        "parameters": _obj({
            "product": E("Loan product", ["personal_loan", "business_loan", "home_loan", "loan_against_property",
                                          "gold_loan", "vehicle_loan"]),
            "monthly_income": I("Net monthly income (salaried) or average monthly income from ITR (self-employed), Rs"),
            "employment_type": E("Employment", ["salaried", "self_employed"]),
            "existing_emis": I("Total current EMIs per month, Rs (0 if none)"),
            "credit_score_band": E("Approximate credit score", ["750_plus", "650_749", "below_650", "unknown"]),
            "requested_amount": I("Amount the customer wants, Rs, if said"),
            "worst_dpd_last_12_months": I("Worst days-past-due in the last 12 months (0 if always on time)"),
            "dpd_90_plus_last_24_months": B("Any 90+ days late payment in the last 24 months"),
            "current_overdue_amount": I("Amount currently overdue on any loan or card, Rs (0 if none)"),
            "settled_or_written_off": B("Any loan settled or written off in the last 3 years"),
            "enquiries_last_3_months": I("Number of loan or card applications in the last 3 months"),
            "bounces_last_6_months": I("EMI or cheque bounces in the bank statement in the last 6 months"),
            "business_vintage_years": I("Years in business (self-employed)"),
        }, ["product", "monthly_income", "employment_type"]),
    },
    "calculate_emi": {
        "name": "calculate_emi",
        "description": "Calculate the exact EMI, total interest and total payable for a loan amount, annual "
                       "interest rate and tenure. Use it whenever the caller asks about EMI for a specific amount.",
        "parameters": _obj({"amount": I("Loan amount, Rs"), "annual_rate": {"type": "NUMBER", "description": "Annual rate %"},
                            "tenure_months": I("Tenure in months")}, ["amount", "annual_rate", "tenure_months"]),
    },
    "create_customer_lead": {
        "name": "create_customer_lead",
        "description": "Create a loan application lead in the CRM for a customer (the caller or the partner's "
                       "customer) after the eligibility check, and automatically send the product's document "
                       "checklist and upload link on WhatsApp. Call once per customer.",
        "parameters": _obj({
            "customer_name": S("Customer name"), "city": S("City"),
            "product": E("Loan product", ["personal_loan", "business_loan", "home_loan", "loan_against_property",
                                          "gold_loan", "vehicle_loan"]),
            "amount": I("Requested or eligible amount, Rs"), "monthly_income": I("Monthly income, Rs"),
            "employment_type": E("Employment", ["salaried", "self_employed"]),
            "existing_emis": I("Existing EMIs per month, Rs"),
            "credit_score_band": E("Approximate credit score", ["750_plus", "650_749", "below_650", "unknown"]),
            "language": S("Language for WhatsApp messages"),
            "sourced_by": S("Partner or prospect name if they are sourcing it for a customer, else 'self'"),
            "notes": S("Purpose, urgency, anything useful for the credit team"),
        }, ["customer_name", "product", "amount", "employment_type"]),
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

LOAN = ["check_indicative_eligibility", "calculate_emi", "create_customer_lead"]
MODE_TOOLS = {
    "onboarding": ["get_policy_answer", "create_prospect_lead", "send_whatsapp", *LOAN, "handoff_to_rm"],
    "service": ["get_policy_answer", "lookup_partner", "get_file_status", "request_documents",
                "get_payout_status", "send_whatsapp", "raise_ticket", *LOAN, "handoff_to_rm"],
    "sales": ["get_policy_answer", "lookup_partner", "log_call_outcome", "schedule_callback",
              "record_opt_out", "send_whatsapp", *LOAN, "handoff_to_rm"],
}

# Indicative pricing grid by product and credit band (annual %, late-2026 market ranges; lender decides).
RATE_GRID = {
    "personal_loan": {"750_plus": (10.5, 14), "650_749": (14, 20), "below_650": (20, 28), "unknown": (10.5, 24)},
    "business_loan": {"750_plus": (14, 18), "650_749": (18, 24), "below_650": (22, 28), "unknown": (14, 24)},
    "home_loan": {"750_plus": (7.25, 8.75), "650_749": (8.75, 10.5), "below_650": (10.5, 12.5), "unknown": (7.25, 12.5)},
    "loan_against_property": {"750_plus": (9, 11), "650_749": (11, 13.5), "below_650": (13.5, 15), "unknown": (9, 15)},
    "gold_loan": {b: (8.5, 12) for b in ("750_plus", "650_749", "below_650", "unknown")},
    "vehicle_loan": {"750_plus": (8, 10), "650_749": (10, 14), "below_650": (14, 18), "unknown": (8, 18)},
}
TENURE = {"personal_loan": 60, "business_loan": 36, "home_loan": 240, "loan_against_property": 120,
          "gold_loan": 12, "vehicle_loan": 60}
# Product ceilings so the indicative figure stays realistic (vehicle and gold loans are limited by the asset).
CAP = {"personal_loan": 4_000_000, "business_loan": 5_000_000, "vehicle_loan": 2_500_000,
       "home_loan": 50_000_000, "loan_against_property": 50_000_000}
DOCS_TOPIC = {"personal_loan": "documents_personal_loan", "business_loan": "documents_business_loan",
              "home_loan": "documents_home_loan", "loan_against_property": "documents_lap",
              "gold_loan": "gold_loan", "vehicle_loan": "documents_personal_loan"}


def inr(n: float) -> str:
    """Indian digit grouping: 6590000 -> 65,90,000"""
    n = int(round(n)); s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if n < 0 else "") + s


def say_amount(n: float) -> str:
    """Spoken form in lakh/crore, e.g. 6590000 -> '65.9 lakh rupees (Rs 65,90,000)'"""
    n = float(n)
    if n >= 1e7:
        v = f"{n / 1e7:.2f}".rstrip("0").rstrip("."); w = f"{v} crore"
    elif n >= 1e5:
        v = f"{n / 1e5:.1f}".rstrip("0").rstrip("."); w = f"{v} lakh"
    else:
        w = f"{inr(n)}"
    return f"{w} rupees (Rs {inr(n)})"


def _emi_to_principal(emi: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 1200
    return emi * ((1 + r) ** months - 1) / (r * (1 + r) ** months)


def _emi(principal: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 1200
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def credit_screen(args: dict) -> dict:
    """Typical lender credit norms. Returns decision clear / caution / likely_decline with reasons and advice."""
    product = args.get("product", "personal_loan")
    unsecured = product in ("personal_loan", "business_loan")
    hard, soft, advice = [], [], []
    dpd = int(args.get("worst_dpd_last_12_months") or 0)
    overdue = int(args.get("current_overdue_amount") or 0)
    enq = int(args.get("enquiries_last_3_months") or 0)
    bounces = int(args.get("bounces_last_6_months") or 0)
    vintage = args.get("business_vintage_years")
    if args.get("settled_or_written_off"):
        hard.append("a settled or written-off loan in the last 3 years")
        advice.append("Close it fully, take a no-dues letter and get the bureau updated before applying")
    if args.get("dpd_90_plus_last_24_months"):
        (hard if unsecured else soft).append("a 90+ days late payment in the last 2 years")
    if dpd >= 30:
        (hard if unsecured and dpd >= 60 else soft).append(f"{dpd} days late payment in the last 12 months")
        advice.append("Keep the next 6-12 EMIs on time; a secured loan may be easier now")
    elif 0 < dpd < 30:
        soft.append("minor EMI delays in the last year (usually tolerated)")
    if overdue > 5000:
        hard.append(f"Rs {inr(overdue)} currently overdue")
        advice.append("Clear the overdue first and keep the payment proof")
    elif overdue > 0:
        soft.append("a small current overdue")
        advice.append("Pay it and keep the receipt for login")
    if enq > 4:
        soft.append(f"{enq} loan enquiries in 3 months")
        advice.append("Avoid more applications; one platform login checks many lenders without extra enquiries")
    if bounces > 2:
        (hard if unsecured else soft).append(f"{bounces} bounces in the last 6 months")
    elif bounces > 0:
        soft.append("a bounce in the bank statement")
    if args.get("employment_type") == "self_employed" and vintage is not None and int(vintage) < 2:
        (hard if unsecured else soft).append("business vintage under 2 years")
    if args.get("credit_score_band") == "below_650" and unsecured:
        soft.append("credit score below 650")
    decision = "likely_decline" if hard else ("caution" if soft else "clear")
    return {"decision": decision, "reasons": hard + soft,
            "advice": ". ".join(dict.fromkeys(advice)) or "Keep documents genuine and complete for the best chance."}


def eligibility(args: dict) -> dict:
    product = args.get("product", "personal_loan")
    band = args.get("credit_score_band") or "unknown"
    income = max(0, int(args.get("monthly_income") or 0))
    emis = max(0, int(args.get("existing_emis") or 0))
    req = int(args.get("requested_amount") or 0)
    salaried = args.get("employment_type", "salaried") == "salaried"
    lo, hi = RATE_GRID.get(product, RATE_GRID["personal_loan"]).get(band, (10, 24))
    months = TENURE.get(product, 60)
    foir = (0.6 if income >= 100_000 else 0.5) if salaried else 0.55
    emi_cap = max(0, income * foir - emis)
    mid = round((lo + hi) / 2, 1)
    amount = _emi_to_principal(emi_cap, mid, months) if emi_cap else 0
    capped = product in CAP and amount > CAP[product]
    if product in CAP:
        amount = min(amount, CAP[product])
    if band == "below_650" and product in ("personal_loan", "business_loan"):
        amount *= 0.5  # weaker profiles get smaller unsecured limits
    amount = int(amount // 50_000 * 50_000)
    out = {"rate_range_say": f"about {lo} to {hi} percent a year (indicative)", "tenure_months": months,
           "max_eligible_say": say_amount(amount) if amount else "not enough repayment capacity right now",
           "max_eligible_rupees": amount}
    if req:
        fits = req <= amount
        out["requested_say"] = say_amount(req)
        out["requested_fits"] = fits
        out["emi_for_requested_say"] = f"about Rs {inr(_emi(req, mid, months))} per month at about {mid}% for {months} months"
        out["say_this"] = ((f"Yes: {say_amount(req).split(' (')[0]} fits within the indicative eligibility. "
                            f"EMI would be {out['emi_for_requested_say']}. ") if fits else
                           (f"{say_amount(req).split(' (')[0]} is above the indicative eligibility of "
                            f"{out['max_eligible_say'].split(' (')[0]}; suggest a lower amount, a longer tenure or a "
                            f"co-applicant. ")) + "Final amount and rate are decided by the lender."
    else:
        out["say_this"] = (f"Indicatively eligible up to {out['max_eligible_say'].split(' (')[0]} at "
                           f"{out['rate_range_say']}. Final amount and rate are decided by the lender.")
    screen = credit_screen(args)
    if screen["decision"] != "clear":
        out["credit_screen"] = screen
        if screen["decision"] == "likely_decline":
            out["say_this"] = ("Based on the credit history shared, most lenders would decline this right now: "
                               + "; ".join(screen["reasons"]) + ". " + screen["advice"])
        else:
            out["say_this"] += " Note: " + "; ".join(screen["reasons"]) + ". " + screen["advice"]
    notes = []
    if capped and product == "vehicle_loan":
        notes.append("Vehicle loans are limited by the vehicle's on-road price (usually 85-100% funded).")
    if product == "gold_loan":
        out["max_eligible_say"] = "depends on gold weight and purity"
        out["say_this"] = "Gold loan amount is about 75 to 85 percent of the gold's value, depending on loan size (RBI caps)."
    if product in ("home_loan", "loan_against_property"):
        notes.append("Also limited by property value (home loan 75-90% LTV, LAP about 50-70%).")
    if band == "below_650" and product in ("personal_loan", "business_loan"):
        notes.append("Credit score below 650 makes unsecured approval difficult; a secured loan may work better.")
    if notes:
        out["notes"] = " ".join(notes)
    return out

CONVERTED = {"lead_shared", "meeting_booked", "will_log_files_this_week"}

WA_TEXT = {
    "signup_link": "Here is your partner sign-up link: https://partners.example.com/join . It takes about 10 minutes.",
    "udyam_guide": "How to get a free Udyam registration (choose NIC code 64 - financial services): https://udyamregistration.gov.in",
    "document_upload_link": "Please upload the pending documents here: https://partners.example.com/upload",
    "payout_statement": "Your payout statement is ready on the partner dashboard. Raise your invoice after the 20th.",
    "callback_confirmation": "Your callback is confirmed. Your RM will call you at the time you chose.",
    "product_brochure": "This month's partner offer and product brochure: https://partners.example.com/offers",
    "document_checklist": "Document checklist for your loan, and the secure upload link: https://partners.example.com/upload",
}


def declarations(mode: str) -> list[dict]:
    return [DECL[n] for n in MODE_TOOLS[mode]]


def execute(crm: CRM, call: dict, name: str, args: dict[str, Any]) -> tuple[dict, list[dict]]:
    """Run a tool. Returns (result_for_model, ui_events)."""
    cid = call["call_id"]
    ev: list[dict] = []
    if name not in MODE_TOOLS.get(call["mode"], []):
        return {"error": f"Tool {name} is not available in this call."}, ev
    # Same tool with the same arguments twice in one call: return the earlier result instead of acting again.
    key = name + "|" + repr(sorted((k, str(v)) for k, v in args.items()))
    cache = call.setdefault("tool_cache", {})
    if key in cache:
        return {**cache[key], "note": "Already done earlier in this call. Do not repeat what you said; move on."}, ev
    result, ev = _execute(crm, call, name, args)
    if "error" not in result:
        cache[key] = result
    return result, ev


def _execute(crm: CRM, call: dict, name: str, args: dict[str, Any]) -> tuple[dict, list[dict]]:
    cid = call["call_id"]
    ev: list[dict] = []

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

    if name == "check_indicative_eligibility":
        res = eligibility(args)
        ev.append({"type": "crm", "text": f"Eligibility check ({str(args.get('product')).replace('_', ' ')}): "
                   f"{res['say_this']}"})
        call.setdefault("eligibility", []).append({"args": args, "result": res})
        return res, ev

    if name == "calculate_emi":
        p_, r_, n_ = float(args.get("amount") or 0), float(args.get("annual_rate") or 0), int(args.get("tenure_months") or 0)
        if p_ <= 0 or r_ <= 0 or n_ <= 0:
            return {"error": "Need amount, rate and tenure"}, ev
        emi = _emi(p_, r_, n_); total = emi * n_
        res = {"emi_say": f"Rs {inr(emi)} per month", "total_interest_say": say_amount(total - p_),
               "total_payable_say": say_amount(total),
               "say_this": f"For {say_amount(p_).split(' (')[0]} at {r_}% for {n_} months, the EMI is about Rs {inr(emi)} "
                           f"a month; total interest about {say_amount(total - p_).split(' (')[0]}."}
        ev.append({"type": "crm", "text": "EMI: " + res["say_this"]})
        return res, ev

    if name == "create_customer_lead":
        lid = crm.next_id("LL")
        rec = {"lead_id": lid, "created": _ts(), "call_id": cid, "status": "Docs requested", **args}
        crm.loan_leads.insert(0, rec)
        docs = knowledge.lookup(DOCS_TOPIC.get(args.get("product"), "documents_personal_loan"))
        sent = call.setdefault("wa_sent", [])
        msg = {"time": _ts(), "to": args.get("sourced_by") if args.get("sourced_by") not in (None, "", "self")
               else args.get("customer_name"), "template": "document_checklist", "language": args.get("language", ""),
               "text": WA_TEXT["document_checklist"], "context": docs[:300], "call_id": cid}
        if "document_checklist" not in sent:
            sent.append("document_checklist")
            crm.whatsapp.insert(0, msg)
            ev.append({"type": "whatsapp", "message": msg})
        amt = args.get("amount") or 0
        ev.append({"type": "crm", "text": f"Loan lead {lid}: {args.get('customer_name')} - "
                   f"{str(args.get('product')).replace('_', ' ')} {say_amount(amt).split(' (')[0]}", "record": rec})
        crm.log("crm", f"Loan lead {lid} created for {args.get('customer_name')}", cid)
        call["converted"] = True if call["mode"] == "sales" else call.get("converted", False)
        return {"created": True, "lead_id": lid, "whatsapp": "Document checklist and upload link sent",
                "next": "Tell the caller the lead is created, the checklist is on WhatsApp, and the file will be "
                        "logged with the best-matched lenders once documents are uploaded."}, ev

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
