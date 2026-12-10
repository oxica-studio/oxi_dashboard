#!/usr/bin/env python3
"""Write a fully synthetic dataset to sample/ so the dashboard can be built without real data.
None of these numbers belong to a real company."""
import json, random, datetime as dt
from pathlib import Path
random.seed(7); out = Path(__file__).parent
vendors = [("ACME CONSULTING CLIENT NV", 12100, "Revenue", 1), ("ANTHROPIC", -21.78, "", 1), ("OPENAI *CHATGPT SUBSCR", -21.78, "", 1),
           ("Telenet BV", -120, "", 1), ("BMW FINANCIAL SERVICES BELGIUM NV", -650, "", 1), ("Electra", -35, "", 2),
           ("RESTAURANT DE MOLEN", -60, "", 2), ("TRANSIP B.V.", -15, "", 1), ("Xerius Sociaal Verzekeringsfonds", -2500, "", 0.34),
           ("BTW Ontvangsten Brussel", -6000, "", 0.34), ("Team Bedrijfsvoorheffing", -2800, "", 0.34), ("Coolblue N.V.", -180, "", 0.3)]
tx, i = [], 1
for m in range(12):
    y, mo = 2026 + (m + 6) // 12, (m + 6) % 12 + 1
    for name, amt, _, freq in vendors:
        n = int(freq) + (1 if random.random() < freq % 1 else 0)
        for _ in range(n):
            a = round(amt * random.uniform(0.85, 1.15), 2) if "CLIENT" not in name else amt
            tx.append({"id": i, "date": f"{y}-{mo:02d}-{random.randint(1,28):02d}", "amount": str(a), "currency": "EUR",
                       "counterparty": name, "description": name, "status": "booked", "documents": []}); i += 1
tx.sort(key=lambda t: t["date"], reverse=True)
(out / "transactions.json").write_text(json.dumps({"transactions": tx}, indent=1))
ledger = {"periods": [
  {"key": "FY1", "label": "Year 1 (sample)", "start": "2025-07-01", "end": "2026-06-30", "months": 12,
   "balances": {"700000": -120000, "745501": -3000, "618000": 48000, "618300": 10000, "611120": 7800, "611101": 600, "612620": 1400,
                "612410": 2400, "614410": 900, "612100.software": 800, "630000": 1000, "670200": 9000},
   "bank": 30000, "reserves_after": 36100, "cit_liability": 9000},
  {"key": "FY2Q1", "label": "Year 2, Q1 (sample)", "start": "2026-07-01", "end": "2026-09-30", "months": 3,
   "balances": {"700000": -30000, "745501": -750, "618000": 12000, "618300": 2500, "611120": 1950, "611101": 150, "612620": 350,
                "612410": 600, "614410": 250, "612100.software": 200}, "bank": 45000}]}
(out / "ledger.json").write_text(json.dumps(ledger, indent=1))
cats = ["Housing & office rent", "Car", "Office & IT", "Fees & memberships", "Insurance", "Restaurants, travel & misc", "Director pay",
        "Depreciation", "Other operating costs", "Financial costs"]
def yr(k, lab, s, e, mths, rev, f):
    return {"key": k, "label": lab, "start": s, "end": e, "months": mths, "revenue": rev, "other_income": 3000 * f,
            "costs": dict(zip(cats, [x * f for x in [2000, 10000, 3000, 2500, 3000, 3000, 60000, 1000, 500, 200]])),
            "tax": 7000 * f, "net_profit": 28000 * f, "cash_end": 40000 * f}
plan = {"source": "Synthetic sample plan", "years": [yr("FY1", "2025-26", "2025-07-01", "2026-06-30", 12, 118000, 1),
        yr("FY2", "2026-27", "2026-07-01", "2027-06-30", 12, 125000, 1.05), yr("FY3", "2027-28", "2027-07-01", "2028-06-30", 12, 130000, 1.1)]}
(out / "business_plan.json").write_text(json.dumps(plan, indent=1))
(out / "meta.json").write_text(json.dumps({"company": "Sample BV", "bank_balance": 48000, "capital_paid_up_on": "2025-07-01",
    "founded": "2025-07-01", "unmatched": [{"date": "2026-11-02", "counterparty": "Coolblue", "amount": -180}]}, indent=1))
print("sample written")
