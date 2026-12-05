"""Nyra's knowledge base.

Two kinds of entries:
1. Platform policy (how working with us works) - mock for the demo.
2. General Indian lending knowledge - loan types, indicative interest-rate ranges, documents, process,
   credit score, charges and RBI rules - so Nyra can educate partners and their customers.

Rates are indicative market ranges compiled in late 2026 from public lender/aggregator data. They move with
the RBI repo rate and every lender prices on the borrower's profile, so Nyra must always present them as
"indicative" and say the final rate comes from the lender after credit assessment.
In production this becomes a Vertex AI Search data store over the real policy documents.
"""

RATE_NOTE = ("These are indicative market ranges as of late 2026; the actual rate is decided by the lender "
             "after credit assessment and changes with RBI policy.")

KB = {
    # ------------------------------------------------------------------ platform (demo)
    "partner_registration": (
        "To register as a partner (DSA) you need: PAN, Aadhaar, a bank account in the firm's or proprietor's "
        "name, and a business registration proof that shows financial activity. If you have no such proof, get a "
        "free Udyam registration with NIC code 64 (financial service activities). Registration is online and "
        "takes about 10 minutes; Nyra or the RM sends the link on WhatsApp."
    ),
    "platform_advantage": (
        "As a lending service provider the platform gives partners access to many banks and NBFCs with "
        "differentiated policies and products compared with the open market, so more customers get approved. One "
        "login checks eligibility across lenders using a unified algorithm, there is no credit bureau enquiry hit "
        "on the customer when the file is logged on the platform, and multifunding is possible."
    ),
    "products": (
        "On the platform: personal loans for salaried customers from Rs 50,000 to Rs 40 lakh, and unsecured "
        "business loans for self-employed customers up to Rs 50 lakh. Exact eligibility depends on the lender."
    ),
    "payout_cycle": (
        "Partner payouts are monthly. Disbursals of a month appear in the MIS published on the 20th of the next "
        "month. The partner raises an invoice from the partner dashboard after the 20th and payout is released "
        "between the 25th and month-end. No invoice, no payout. TDS of 2% is deducted."
    ),
    "approval_and_rates": (
        "Approval, interest rate, amount and timeline are always decided by the lender after credit assessment. "
        "Nobody, including Nyra or an RM, can guarantee approval, a rate or a timeline."
    ),
    "sub_dsa": (
        "Partners who cannot yet register as a main DSA are first helped to get a Udyam registration so they can "
        "onboard directly; sub-DSA arrangements are a last resort."
    ),

    # ------------------------------------------------------------------ loan types and indicative rates
    "loan_types_overview": (
        "Main retail and MSME loans in India. Unsecured: personal loan, unsecured business loan, credit-card "
        "loans, short-term salary-advance (payday) loans. Secured: home loan, loan against property (LAP), gold "
        "loan, vehicle loan (car, two-wheeler, commercial vehicle), education loan, loan against securities or "
        "FD. MSME working capital: cash credit, overdraft, invoice/bill discounting, Mudra loans and "
        "CGTMSE-guaranteed loans. Secured loans are cheaper because the lender holds collateral."
    ),
    "personal_loan": (
        "Personal loan: unsecured, for salaried (and some self-employed) borrowers, any personal purpose. "
        "Indicative rates: about 8.75% to 28% a year at banks and large NBFCs; some NBFC and fintech lenders "
        "charge up to about 44% for higher-risk profiles. Tenure usually 1 to 5 years (some up to 7). Amounts up "
        "to Rs 40-50 lakh depending on income. Processing fee 0% to about 6% of the amount plus GST. Best rates go "
        "to a high credit score, stable employer and strong income. " + RATE_NOTE
    ),
    "business_loan": (
        "Unsecured business loan: for self-employed individuals, proprietors, partnerships and companies, for "
        "working capital or expansion. Indicative rates: roughly 14% to 24% a year at NBFCs, sometimes lower at "
        "banks for strong profiles. Usually needs 2 to 3 years of business vintage, ITR-based income, a 12-month "
        "bank statement with healthy balances and few bounces, and a good credit score. Tenure 1 to 5 years. "
        + RATE_NOTE
    ),
    "home_loan": (
        "Home loan: to buy, build or renovate a home, or transfer an existing home loan (balance transfer). "
        "Indicative rates: about 7.1% to 12.6% a year; public-sector banks start lowest, housing finance companies "
        "are higher for weaker profiles. Most are floating rate linked to an external benchmark such as the RBI "
        "repo rate. RBI loan-to-value caps: up to 90% of property value for loans up to Rs 30 lakh, 80% for Rs 30-75 "
        "lakh, 75% above Rs 75 lakh. Tenure up to 30 years. No foreclosure or prepayment penalty on floating-rate "
        "loans to individuals. Tax benefits under Section 80C (principal) and Section 24(b) (interest) in the old "
        "tax regime. " + RATE_NOTE
    ),
    "loan_against_property": (
        "Loan against property (LAP): secured loan against a residential or commercial property the borrower "
        "owns, used for business or personal needs. Indicative rates start around 8% to 9% at banks and go to "
        "about 14% to 15% at NBFCs. Loan-to-value usually 50% to 70% of market value (lower for commercial or "
        "industrial property). Tenure up to 15 years. Needs clear title, property documents and legal and "
        "technical verification. " + RATE_NOTE
    ),
    "gold_loan": (
        "Gold loan: secured against gold jewellery or coins. Indicative rates about 8.5% to 11% for most "
        "customers, up to around 23% to 26% for special or high-LTV schemes. RBI caps the loan-to-value ratio by "
        "ticket size: about 85% for loans up to Rs 2.5 lakh, 80% for Rs 2.5-5 lakh and 75% above Rs 5 lakh. Very fast, little "
        "paperwork (KYC only), tenure 3 to 36 months, bullet or EMI repayment. " + RATE_NOTE
    ),
    "vehicle_loan": (
        "Vehicle loan: secured against the vehicle (hypothecation). New car loans start around 7.5% to 9% a year at "
        "banks; used-car loans about 11% to 18%; two-wheeler and commercial-vehicle loans are usually higher. "
        "Funding up to 85% to 100% of on-road price for new cars. Tenure usually up to 7 years. " + RATE_NOTE
    ),
    "education_loan": (
        "Education loan: for studies in India or abroad, covering fees, living and travel. Loans up to about "
        "Rs 7.5 lakh are usually without collateral (often CGFSEL-guaranteed); larger loans need collateral or a "
        "co-applicant. Repayment starts after the course plus a moratorium. Interest paid gets tax deduction under "
        "Section 80E. Rates vary widely by lender, course and collateral."
    ),
    "msme_working_capital": (
        "MSME working capital: cash credit and overdraft limits (interest only on the amount used), invoice or "
        "bill discounting, and term loans. Government-backed options: PM Mudra Yojana for micro units in Shishu "
        "(up to Rs 50,000), Kishore (up to Rs 5 lakh), Tarun (up to Rs 10 lakh) and Tarun Plus (up to Rs 20 lakh "
        "for borrowers who repaid an earlier Tarun loan); and CGTMSE guarantee cover for collateral-free MSME loans. "
        "Udyam registration helps access these schemes."
    ),
    "payday_loan": (
        "Short-term personal loan or salary advance: small amounts for salaried people, tenure from a few weeks "
        "to a few months, very fast digital approval. Costs are much higher than normal personal loans, so the "
        "Key Fact Statement and annual percentage rate (APR) must be checked before borrowing."
    ),

    # ------------------------------------------------------------------ documents
    "documents_personal_loan": (
        "Personal loan documents: PAN, Aadhaar (or other officially valid KYC), last 3 months' salary slips, "
        "6 months' bank statement showing salary credits, Form 16 or ITR if asked, current address proof, and "
        "company ID for some lenders."
    ),
    "documents_business_loan": (
        "Business loan documents: PAN and Aadhaar of applicants and co-applicants, business PAN, business "
        "registration proof (Udyam, GST certificate, shop and establishment licence, partnership deed or company "
        "incorporation documents), last 12 months' bank statement, last 2 to 3 years' ITR with computation of "
        "income, balance sheet and P&L (audited if applicable), GST returns if registered, and office or residence "
        "ownership proof."
    ),
    "documents_home_loan": (
        "Home loan documents: KYC (PAN, Aadhaar), income proof (salary slips and Form 16 for salaried; 2 to 3 years' "
        "ITR and financials for self-employed), 6 to 12 months' bank statement, and property documents: sale "
        "agreement or allotment letter, title chain documents, approved building plan, NOC from builder or society, "
        "and own-contribution payment receipts."
    ),
    "documents_lap": (
        "LAP documents: KYC and income documents as for a business or home loan, plus the property's title deed "
        "and previous chain documents, approved plan, latest property tax receipt, encumbrance certificate, and an "
        "existing loan statement if the property is already mortgaged."
    ),

    # ------------------------------------------------------------------ process, eligibility, credit
    "loan_process": (
        "Typical loan journey in India: 1) Lead and eligibility check (income, obligations, credit score). "
        "2) Application and login with KYC and documents. 3) Credit bureau pull and underwriting by the lender. "
        "4) Verification: personal discussion, residence and office checks, bank-statement and ITR analysis; for "
        "secured loans also legal and technical valuation of the property. 5) Sanction letter with amount, rate, "
        "tenure and the Key Fact Statement. 6) Acceptance, loan agreement and e-sign, and repayment set-up through "
        "e-NACH. 7) Disbursal directly into the borrower's bank account (or to the seller or builder for home "
        "loans). Personal loans can take from same day to a few days; home loans and LAP usually 1 to 3 weeks."
    ),
    "eligibility_basics": (
        "Common eligibility rules of thumb: age about 21 to 60 at application (loan should end before about 60 to "
        "65); for salaried, minimum net salary often Rs 15,000 to 25,000 a month and 1 to 2 years' work experience; "
        "for self-employed, 2 to 3 years' business vintage and ITR showing income. Lenders cap total EMIs at about "
        "40% to 60% of monthly income (FOIR, fixed obligation to income ratio). A co-applicant with income can "
        "increase eligibility. Each lender has its own policy."
    ),
    "credit_score": (
        "Credit score (CIBIL and other bureaus such as Experian, Equifax and CRIF High Mark) ranges from 300 to "
        "900. Around 750 and above is generally considered good and gets the best rates; 650 to 750 may get a loan "
        "at higher rates; below about 650 is difficult for unsecured loans. Late payments (DPD), settled or "
        "written-off accounts, high credit-card utilisation and many recent loan enquiries pull the score down. "
        "Repeated hard enquiries from applying to many lenders separately also hurt; one platform login avoids "
        "multiple enquiries."
    ),
    "charges_and_prepayment": (
        "Common charges: processing fee (often 0.5% to 3%, up to 6% for some unsecured loans) plus 18% GST on "
        "fees, stamp duty as per state, EMI bounce charges and penal charges for late payment (RBI requires penal "
        "charges, not penal interest, and they must be disclosed). Prepayment: RBI bars prepayment or foreclosure "
        "charges on floating-rate loans to individuals, and from January 2026 also on floating-rate loans to "
        "individuals and micro and small enterprises for business (with conditions). Fixed-rate loans may carry "
        "foreclosure charges (often 2% to 5% of outstanding) as per the loan agreement and Key Fact Statement."
    ),
    "emi_basics": (
        "EMI depends on amount, rate and tenure. Examples: Rs 5 lakh at 12% a year for 3 years is about Rs 16,600 a "
        "month; Rs 30 lakh at 8.5% for 20 years is about Rs 26,000 a month. A longer tenure lowers the EMI but "
        "increases total interest. Always compare the annual percentage rate (APR), which includes fees, not "
        "just the headline rate."
    ),
    "rbi_digital_lending": (
        "RBI digital lending rules borrowers should know: the lender must give a Key Fact Statement (KFS) with the "
        "annual percentage rate (all-in cost) before the loan; disbursal and repayment go directly between the "
        "borrower's bank account and the regulated lender, never through a third-party pool account; the "
        "borrower gets a cooling-off period to exit the loan by repaying principal and proportionate APR without "
        "penalty; no automatic increase in credit limit without consent; the app can access data only with "
        "explicit consent; and every lender and LSP must name a grievance redressal officer. Complaints not "
        "resolved within 30 days can go to the RBI Ombudsman."
    ),
    "dsa_conduct": (
        "Rules for loan partners (DSAs): the DSA works on behalf of the lender and earns payout from the lender, so "
        "the DSA must not charge the customer any fee for the loan; must not promise approval, rates or "
        "timelines; must not alter or create documents; must collect only genuine documents with customer "
        "consent; must disclose which lender the loan is from; and must follow the lender's fair practices code. "
        "Any document fraud leads to immediate termination and legal action."
    ),
    "fraud_red_flags": (
        "Fraud red flags to warn customers about: anyone asking for an upfront fee or 'file charge' to guarantee "
        "approval, apps not linked to an RBI-regulated bank or NBFC, requests for OTPs or card PINs, loans "
        "disbursed from personal accounts, and threats or harassment during recovery. Customers can verify a "
        "lender on the RBI website and report illegal lending apps on the Sachet portal."
    ),
}

TOPICS = list(KB.keys())


def lookup(topic: str) -> str:
    topic = (topic or "").lower().strip()
    if topic in KB:
        return KB[topic]
    for k, v in KB.items():
        if any(w in k for w in topic.replace("-", "_").split("_") if len(w) > 3):
            return v
    return "No policy found for that topic. Say an RM will confirm and offer a callback."
