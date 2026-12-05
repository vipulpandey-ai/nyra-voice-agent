"""In-memory mock CRM for the Nyra prototype.

Everything here is fictional demo data. In production these functions call the
NEXUS CRM API; the shapes are kept close to that so the swap is mechanical.
"""
from __future__ import annotations

import copy
import itertools
import time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def now_ist() -> datetime:
    return datetime.now(IST)


def _ts() -> str:
    return now_ist().strftime("%d %b %H:%M")


SEED_PARTNERS = {
    "P1001": {
        "partner_id": "P1001", "name": "Ramesh Patel", "phone": "+91 98250 11223",
        "city": "Ahmedabad", "language": "Gujarati", "status": "active",
        "rm": "Ankit Sharma", "consent_calls": True, "dnd": False, "opted_out": False,
        "last_disbursal_days_ago": 6,
    },
    "P1002": {
        "partner_id": "P1002", "name": "Sunita Deshmukh", "phone": "+91 98220 44556",
        "city": "Pune", "language": "Marathi", "status": "dormant",
        "rm": "Neha Gupta", "consent_calls": True, "dnd": False, "opted_out": False,
        "last_disbursal_days_ago": 74,
    },
    "P1003": {
        "partner_id": "P1003", "name": "Imran Qureshi", "phone": "+91 98110 77889",
        "city": "Delhi", "language": "Hindi", "status": "active",
        "rm": "Ankit Sharma", "consent_calls": True, "dnd": False, "opted_out": False,
        "last_disbursal_days_ago": 12,
    },
    "P1004": {
        "partner_id": "P1004", "name": "Arjun Rao", "phone": "+91 99000 33445",
        "city": "Mumbai", "language": "Marathi", "status": "dormant",
        "rm": "Neha Gupta", "consent_calls": False, "dnd": True, "opted_out": False,
        "last_disbursal_days_ago": 120,
    },
}

SEED_FILES = {
    "F50211": {
        "file_id": "F50211", "partner_id": "P1001", "customer": "Kiran Shah",
        "product": "Personal Loan", "amount": 500000, "lender": "Bank A",
        "stage": "Lender query raised",
        "lender_query": "Salary slips for the last 3 months are not clear; also need a 6-month bank statement.",
        "pending_documents": ["Salary slips (last 3 months)", "Bank statement (6 months)"],
        "updated": "2 days ago",
    },
    "F50212": {
        "file_id": "F50212", "partner_id": "P1001", "customer": "Mehul Joshi",
        "product": "Business Loan", "amount": 1500000, "lender": "NBFC B",
        "stage": "Sanctioned - disbursal in 1-2 working days", "lender_query": None,
        "pending_documents": [], "updated": "today",
    },
    "F50230": {
        "file_id": "F50230", "partner_id": "P1003", "customer": "Rohit Verma",
        "product": "Personal Loan", "amount": 300000, "lender": "NBFC C",
        "stage": "Login done - under credit review", "lender_query": None,
        "pending_documents": [], "updated": "yesterday",
    },
}

SEED_PAYOUTS = {
    "P1001": {"month": "November 2026", "disbursed_amount": 4200000, "payout_rate": "1.75%",
              "payout_amount": 73500, "tds": "2%", "status": "MIS published 20 Dec; raise invoice from dashboard",
              "expected_release": "25-31 Dec"},
    "P1003": {"month": "November 2026", "disbursed_amount": 1800000, "payout_rate": "1.5%",
              "payout_amount": 27000, "tds": "2%", "status": "MIS publishes on 20 Dec",
              "expected_release": "25-31 Dec"},
}

# Simulated historical outbound campaign used for the conversion-lift view.
SEED_BASELINE = {
    "rm_outbound": {"calls": 240, "conversions": 19, "avg_handle_min": 6.5,
                    "languages": ["Hindi", "English", "Bengali"]},
    "nyra_pilot": {"calls": 240, "conversions": 27, "avg_handle_min": 3.4,
                   "languages": ["Hindi", "English", "Bengali", "Gujarati", "Marathi"]},
}


class CRM:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.partners = copy.deepcopy(SEED_PARTNERS)
        self.files = copy.deepcopy(SEED_FILES)
        self.payouts = copy.deepcopy(SEED_PAYOUTS)
        self.prospects: list[dict] = []
        self.loan_leads: list[dict] = []
        self.tickets: list[dict] = []
        self.handoffs: list[dict] = []
        self.whatsapp: list[dict] = []
        self.outcomes: list[dict] = []
        self.calls: list[dict] = []
        self.guardrail_events: list[dict] = []
        self.activity: list[dict] = []
        self._ids = itertools.count(1)
        self.started = time.time()

    # ---------------------------------------------------------------- helpers
    def log(self, kind: str, text: str, call_id: str | None = None) -> dict:
        ev = {"time": _ts(), "kind": kind, "text": text, "call_id": call_id}
        self.activity.insert(0, ev)
        del self.activity[200:]
        return ev

    def next_id(self, prefix: str) -> str:
        return f"{prefix}{next(self._ids):04d}"

    def find_partner(self, partner_id: str | None = None, phone: str | None = None) -> dict | None:
        if partner_id and partner_id in self.partners:
            return self.partners[partner_id]
        if phone:
            digits = "".join(c for c in phone if c.isdigit())[-10:]
            for p in self.partners.values():
                if "".join(c for c in p["phone"] if c.isdigit())[-10:] == digits:
                    return p
        return None

    # ------------------------------------------------------------- snapshots
    def metrics(self) -> dict:
        calls = self.calls
        done = [c for c in calls if c.get("ended") and c.get("outcome") not in ("blocked_by_compliance", "connect_failed")]
        langs: dict[str, int] = {}
        for c in done:
            lang = (c.get("summary") or {}).get("language") or c.get("language_hint") or "Unknown"
            langs[lang] = langs.get(lang, 0) + 1
        out_live = [c for c in done if c["mode"] == "sales"]
        out_conv = [c for c in out_live if c.get("converted")]
        base = SEED_BASELINE
        rm_rate = base["rm_outbound"]["conversions"] / base["rm_outbound"]["calls"]
        ny_calls = base["nyra_pilot"]["calls"] + len(out_live)
        ny_conv = base["nyra_pilot"]["conversions"] + len(out_conv)
        ny_rate = ny_conv / ny_calls if ny_calls else 0
        avg_sec = (sum(c.get("duration_sec", 0) for c in done) / len(done)) if done else 0
        return {
            "calls_total": len(calls),
            "calls_completed": len(done),
            "by_mode": {m: sum(1 for c in calls if c["mode"] == m) for m in ("onboarding", "service", "sales")},
            "by_language": langs,
            "avg_call_sec": round(avg_sec),
            "prospects_created": len(self.prospects),
            "loan_leads": len(self.loan_leads),
            "loan_lead_value": sum(int(l.get("amount") or 0) for l in self.loan_leads),
            "hot_prospects": sum(1 for p in self.prospects if p["grade"] == "HOT"),
            "whatsapp_sent": len(self.whatsapp),
            "tickets": len(self.tickets),
            "handoffs": len(self.handoffs),
            "guardrail_interventions": len(self.guardrail_events),
            "blocked_outbound": sum(1 for g in self.guardrail_events if g["type"] == "preflight_block"),
            "rm_minutes_saved": round(sum(c.get("duration_sec", 0) for c in done) / 60 * 1.9, 1),
            "conversion": {
                "rm_baseline_rate": round(rm_rate * 100, 1),
                "nyra_rate": round(ny_rate * 100, 1),
                "lift_pct": round((ny_rate / rm_rate - 1) * 100, 1) if rm_rate else 0,
                "nyra_calls": ny_calls, "nyra_conversions": ny_conv,
                "rm_calls": base["rm_outbound"]["calls"], "rm_conversions": base["rm_outbound"]["conversions"],
                "live_outbound_calls": len(out_live), "live_conversions": len(out_conv),
                "note": "Baseline and pilot figures are simulated demo data; live demo calls are added on top.",
            },
        }

    def snapshot(self) -> dict:
        return {
            "partners": list(self.partners.values()),
            "files": list(self.files.values()),
            "prospects": self.prospects,
            "loan_leads": self.loan_leads,
            "tickets": self.tickets,
            "handoffs": self.handoffs,
            "whatsapp": self.whatsapp[:50],
            "outcomes": self.outcomes,
            "calls": self.calls[-50:],
            "guardrail_events": self.guardrail_events[:50],
            "activity": self.activity[:60],
            "metrics": self.metrics(),
        }


crm = CRM()
