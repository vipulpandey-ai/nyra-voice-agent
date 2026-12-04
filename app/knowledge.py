"""Policy knowledge base (mock). In production this is a Vertex AI Search data
store over the real product and lender policy documents; the agent only answers
from what this returns."""

KB = {
    "partner_registration": (
        "To register as a partner (DSA) you need: PAN, Aadhaar, a bank account in the firm's or "
        "proprietor's name, and a business registration proof that shows financial activity. "
        "If you have no such proof, get a free Udyam registration with NIC code 64 (financial service "
        "activities). Registration is online and takes about 10 minutes; your RM or Nyra sends the link on WhatsApp."
    ),
    "platform_advantage": (
        "As a lending service provider the platform gives partners access to many banks and NBFCs with "
        "differentiated policies and products compared with the open market, so more of your customers get "
        "approved. One login checks eligibility across lenders using a unified algorithm, there is no credit "
        "bureau enquiry hit on the customer when the file is logged on the platform, and multifunding is possible."
    ),
    "products": (
        "Personal loans for salaried customers from Rs 50,000 to Rs 40 lakh, and unsecured business loans "
        "for self-employed customers up to Rs 50 lakh. Exact eligibility depends on the lender's policy."
    ),
    "payout_cycle": (
        "Payouts are monthly. Disbursals of a month appear in the MIS published on the 20th of the next month. "
        "The partner raises an invoice from the partner dashboard after the 20th, and payout is released "
        "between the 25th and the end of that month. No invoice, no payout. TDS of 2% is deducted."
    ),
    "documents_personal_loan": (
        "Personal loan: PAN, Aadhaar, last 3 months' salary slips, 6 months' bank statement showing salary "
        "credits, and current address proof."
    ),
    "documents_business_loan": (
        "Business loan: PAN and Aadhaar of applicants, business registration proof, last 12 months' bank "
        "statement, last 2 years' ITR with computation, and GST returns if registered."
    ),
    "approval_and_rates": (
        "Approval and interest rate are always decided by the lender after credit assessment. Nobody, including "
        "Nyra or an RM, can guarantee approval, a rate or a timeline."
    ),
    "sub_dsa": (
        "Partners who cannot yet register as a main DSA are first helped to get a Udyam registration so they can "
        "onboard directly; sub-DSA arrangements are a last resort."
    ),
}


def lookup(topic: str) -> str:
    topic = (topic or "").lower().strip()
    if topic in KB:
        return KB[topic]
    for k, v in KB.items():
        if any(w in k for w in topic.replace("-", "_").split("_") if len(w) > 3):
            return v
    return "No policy found for that topic. Say an RM will confirm and offer a callback."
