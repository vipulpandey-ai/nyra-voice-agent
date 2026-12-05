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


    # ------------------------------------------------------------------ credit policy norms (typical lender practice)
    "cibil_requirements": (
        "Typical minimum bureau scores (CIBIL/Experian/Equifax/CRIF, 300-900 scale); each lender has its own cut-off. "
        "Unsecured personal and business loans: banks usually want 725-750+, large NBFCs 700+, some NBFCs and "
        "fintechs 650+ at higher rates. Home loans: 650-700+ (best pricing at 750-800+). Loan against property: "
        "650-700+. Gold loans: usually no minimum score because the gold secures the loan. New to credit (score "
        "shown as -1 or NA, no history) is not rejection: many lenders fund salaried NTC customers with smaller "
        "amounts. Score alone is not enough: lenders also check DPD history, overdues, settlements and enquiries."
    ),
    "dpd_and_overdue_norms": (
        "DPD (days past due) is how late an EMI was paid; the bureau shows it month by month. Typical lender norms "
        "for unsecured loans: no DPD in the last 6 months; no 30+ DPD in the last 12 months; no 60+ or 90+ DPD in "
        "the last 24-36 months; a few 1-29 DPD instances a year are often tolerated. Secured loans are somewhat more "
        "flexible. Current overdue: should be zero at login; small overdues (often under about Rs 5,000, or on "
        "credit cards) may be accepted only with proof of payment and an updated bureau report. Settled, "
        "written-off or SMA/NPA accounts in the last 3 years lead to decline at most prime lenders; the customer "
        "should close the account with a no-dues letter and get the bureau updated (correction can take 30-45 days). "
        "Guarantor or co-applicant accounts with DPD also count against the customer."
    ),
    "enquiry_norms": (
        "Credit enquiries: every loan or card application by a lender creates a hard enquiry. Many lenders treat "
        "more than about 3-4 unsecured enquiries in the last 3 months, or 6-8 in 6 months, as credit-hungry "
        "behaviour and reduce or decline the limit. Avoid applying to many lenders separately; one platform login "
        "checks eligibility across lenders without multiple enquiries. Soft checks (own score checks) do not count."
    ),
    "bureau_report_reading": (
        "How to read a bureau report: check the score; each account's type, sanctioned amount, current balance, "
        "overdue and the month-wise DPD grid (000 or STD is clean; numbers are days late; SUB, DBT, LSS, SMA, "
        "settled or written-off are serious); enquiries in the last 3, 6 and 12 months; total current EMIs (used "
        "for FOIR); and credit-card utilisation (above about 50-70% of the limit hurts). Mismatched personal "
        "details or unknown accounts should be disputed with the bureau before applying."
    ),
    "banking_norms": (
        "Bank statement checks: salary should be credited to the bank account (cash salary is hard to fund); "
        "inward cheque or EMI bounces in the last 6 months are a major negative (often more than 2-3 bounces means "
        "decline); for business loans lenders look at average bank balance (ABB), often wanting ABB of at least 1.5-2 "
        "times the proposed EMI, healthy credit turnover consistent with GST or ITR, no frequent cash deposits just "
        "before applying, and no large unexplained transfers."
    ),
    "eligibility_salaried": (
        "Salaried eligibility (typical): age 21-58/60 with loan ending by retirement; net monthly salary from about "
        "Rs 15,000-25,000 (higher in metros and for banks); at least 1-2 years' total experience and 6 months to 1 "
        "year in the current job; employer category matters (listed, MNC, PSU and government employees get higher "
        "limits and lower rates). Eligibility is income-based: FOIR (all EMIs including the new one) usually capped "
        "at 50-60% of net income, higher for high earners; some lenders use a multiplier of 10-25 times net monthly "
        "salary for personal loans. Variable pay is often counted partly; rental income may be added with proof."
    ),
    "eligibility_self_employed": (
        "Self-employed eligibility (typical): business vintage of at least 2-3 years (proved by GST, Udyam, shop "
        "licence or ITR history); at least 2 years' ITR. Income = net profit after tax plus depreciation, plus "
        "interest and salary to partners or directors, averaged over 2 years (some lenders use the latest year if "
        "growing). Banking-surrogate programmes use ABB or credit turnover instead of ITR; GST programmes use "
        "declared turnover with a margin assumption. FOIR usually 50-65%. Residence or office ownership, stable "
        "address and a co-applicant (spouse or partner) strengthen the case."
    ),
    "foir_explained": (
        "FOIR (fixed obligation to income ratio) = (existing EMIs + new EMI) divided by net monthly income. Example: "
        "income Rs 1,00,000, existing EMIs Rs 15,000, lender FOIR 55%: maximum total EMIs Rs 55,000, so the new "
        "loan EMI can be up to Rs 40,000. Credit-card minimum dues and loans being closed with proof may be excluded. "
        "Closing small loans before applying can increase eligibility."
    ),
    "emi_calculation": (
        "EMI formula (reducing balance): EMI = P x r x (1+r)^n / ((1+r)^n - 1), where P is the loan amount, r is the "
        "monthly rate (annual rate / 12 / 100) and n is the number of months. Examples: Rs 1 lakh at 12% for 1 year "
        "is about Rs 8,885 a month; Rs 5 lakh at 12% for 3 years about Rs 16,607; Rs 10 lakh at 13% for 5 years about "
        "Rs 22,753; Rs 30 lakh at 8.5% for 20 years about Rs 26,035. Rule of thumb: every Rs 1 lakh at 12% for 5 "
        "years costs about Rs 2,224 a month. Longer tenure lowers EMI but raises total interest. Flat-rate offers "
        "look cheaper but cost almost double: 10% flat is roughly 17-18% reducing. Part-prepayment reduces either the "
        "EMI or the tenure. Under-construction home loans may have pre-EMI (interest only) until full disbursal."
    ),
    "balance_transfer_topup": (
        "Balance transfer (BT): moving an existing loan to a new lender at a lower rate, usually after 6-12 clean EMIs "
        "with no DPD. The new lender closes the old loan and may give a top-up. Check foreclosure charges, new "
        "processing fees and stamp duty against the interest saved."
    ),
    "co_applicant_rules": (
        "Co-applicants: adding an earning spouse, parent or business partner combines incomes and increases "
        "eligibility; the co-applicant's credit report is also checked, so their DPDs or settlements can hurt the "
        "file. Property co-owners must usually be co-applicants on home loans and LAP."
    ),
    "negative_profiles": (
        "Profiles many lenders avoid or treat cautiously (varies by lender): unverifiable or cash income, very short "
        "job or business stability, frequent address changes, some high-risk professions or industries per lender "
        "policy, negative-listed areas, existing legal or recovery cases, and mismatched KYC. A clear, honest file "
        "with genuine documents gets the best outcome; never alter documents."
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
