#!/usr/bin/env python3
"""Build the OXICA finance dashboard as one self-contained HTML file.

Inputs (a folder, default data/private/, never committed):
  transactions.json   list_bank_transactions export  {"transactions":[...]}
  ledger.json         P&L balances per closed fiscal period (from list_account_balances)
  business_plan.json  the financial plan figures
  meta.json           bank balance, unmatched items, company facts
  categories.local.json (optional) personal categorisation rules, checked first

Usage:  python3 dashboard/build.py [--data data/private] [--out dist/dashboard.html]
        python3 dashboard/build.py --data sample --out dist/sample.html
"""
import argparse, json, re, datetime as dt
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAT = 1.21


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def month_range(a, b):
    y, m = map(int, a.split("-")); out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}"); m += 1
        if m == 13: y, m = y + 1, 1
    return out


class Categoriser:
    def __init__(self, *rule_sets):
        self.rules = []
        for rs in rule_sets:
            for r in rs:
                self.rules.append((r["category"], [re.compile(p, re.I) for p in r["match"]]))

    def __call__(self, tx):
        hay = " | ".join([tx.get("counterparty") or "", tx.get("description") or "",
                          ";".join(d.get("title", "") for d in tx.get("documents", []))])
        for cat, pats in self.rules:
            if any(p.search(hay) for p in pats):
                return cat
        return "Overig"


def ledger_category(acct, mapping):
    best = None
    for pre, cat in mapping.items():
        if acct.startswith(pre) and (best is None or len(pre) > len(best[0])):
            best = (pre, cat)
    return best[1] if best else "Diverse"


def summarise_period(period, mapping):
    out = {"revenue": 0.0, "other_income": 0.0, "tax": 0.0, "costs": defaultdict(float)}
    for acct, bal in period["balances"].items():
        cat = ledger_category(acct, mapping)
        if cat in ("revenue", "other_income"):
            out[cat] += -bal
        elif cat == "tax":
            out["tax"] += bal
        else:
            out["costs"][cat] += bal
    out["costs"] = {k: round(v, 2) for k, v in out["costs"].items()}
    tc = sum(out["costs"].values())
    out["total_costs"] = round(tc, 2)
    out["profit_before_tax"] = round(out["revenue"] + out["other_income"] - tc, 2)
    out["net_profit"] = round(out["profit_before_tax"] - out["tax"], 2)
    for k in ("revenue", "other_income", "tax"):
        out[k] = round(out[k], 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data/private"))
    ap.add_argument("--out", default=str(ROOT / "dist/dashboard.html"))
    ap.add_argument("--today", default=None, help="YYYY-MM-DD, defaults to the last transaction date")
    a = ap.parse_args()
    d = Path(a.data)

    txs = [t for t in load(d / "transactions.json")["transactions"] if t.get("status", "booked") == "booked"]
    ledger = load(d / "ledger.json"); plan = load(d / "business_plan.json"); meta = load(d / "meta.json")
    cfg = load(ROOT / "config/categories.json"); taxr = load(ROOT / "config/tax_rules.json")
    lmap = load(ROOT / "config/ledger_map.json")["map"]
    local = load(d / "categories.local.json")["rules"] if (d / "categories.local.json").exists() else []
    cat_of = Categoriser(local, cfg["rules"])
    excluded = set(cfg["excluded"])

    today = a.today or max(t["date"] for t in txs)
    months = month_range(min(t["date"] for t in txs)[:7], today[:7])
    idx = {m: i for i, m in enumerate(months)}
    last_full = months[-2] if len(months) > 1 else months[-1]

    exp = defaultdict(lambda: [0.0] * len(months))
    vendors = defaultdict(lambda: defaultdict(float))
    income = [0.0] * len(months); other_in = [0.0] * len(months); vat_paid = [0.0] * len(months)
    netflow = [0.0] * len(months); uncategorised = defaultdict(float)
    for t in txs:
        amt = float(t["amount"]); m = t["date"][:7]; i = idx[m]; cat = cat_of(t)
        netflow[i] += amt
        if cat == "Revenue":
            income[i] += amt / VAT; continue
        if cat in ("Other income", "Refunds"):
            other_in[i] += amt; continue
        if cat == "VAT (pass-through)":
            vat_paid[i] += -amt; continue
        if cat in excluded:
            continue
        exp[cat][i] += -amt
        vendors[cat][t["counterparty"]] += -amt
        if cat == "Overig":
            uncategorised[t["counterparty"]] += -amt

    # month-end bank balance, walking back from today's balance
    bal = [0.0] * len(months); run = meta["bank_balance"]
    for i in range(len(months) - 1, -1, -1):
        bal[i] = round(run, 2); run -= netflow[i]

    categories = []
    for cat, series in exp.items():
        top = sorted(vendors[cat].items(), key=lambda kv: -kv[1])[:5]
        categories.append({"name": cat, "monthly": [round(x, 2) for x in series], "total": round(sum(series), 2),
                           "top": [[k, round(v, 2)] for k, v in top]})
    categories.sort(key=lambda c: -c["total"])

    periods = {p["key"]: dict(summarise_period(p, lmap), label=p["label"], months=p["months"], start=p["start"], end=p["end"],
                              bank=p.get("bank"), reserves_after=p.get("reserves_after"), cit_liability=p.get("cit_liability"))
               for p in ledger["periods"]}

    # ---- steady-income forecast -------------------------------------------------------------
    fy2 = [m for m in months if "2026-07" <= m <= last_full]
    recent = [income[idx[m]] for m in months[-7:-1]]
    steady_rev = round(sum(recent) / max(1, len(recent)), 2)
    q = periods.get("FY2Q1")
    run_costs = {k: round(v / q["months"] * 12, 2) for k, v in q["costs"].items()} if q else {}
    run_other = round(q["other_income"] / q["months"] * 12, 2) if q else 0
    eff_tax = periods["FY1"]["tax"] / periods["FY1"]["profit_before_tax"] if periods.get("FY1") else taxr["cit_reduced_rate"]

    def fy_forecast(rev_actual, months_actual):
        rev = rev_actual + steady_rev * (12 - months_actual)
        tc = sum(run_costs.values()); pbt = rev + run_other - tc
        tax = max(0.0, pbt * eff_tax)
        return {"revenue": round(rev, 2), "other_income": run_other, "costs": run_costs, "total_costs": round(tc, 2),
                "profit_before_tax": round(pbt, 2), "tax": round(tax, 2), "net_profit": round(pbt - tax, 2)}

    fc_fy2 = fy_forecast(sum(income[idx[m]] for m in fy2), len(fy2))
    fc_fy3 = fy_forecast(0, 0)

    # monthly cash-flow excluding VAT/corporate tax, for the cash forecast
    ops = [netflow[i] + vat_paid[i] for i in range(len(months))]
    avg_ops = sum(ops[-7:-1]) / 6
    vat_due = round(steady_rev * 0.21 * 3 - 300, 2)  # approx. one quarter of output VAT minus input VAT

    data = {
        "meta": {"company": meta["company"], "generated": dt.date.today().isoformat(), "today": today,
                 "first": months[0], "last_full": last_full, "bank_balance": meta["bank_balance"],
                 "capital_paid_up_on": meta.get("capital_paid_up_on"), "founded": meta.get("founded"),
                 "tx_count": len(txs)},
        "months": months, "income": [round(x, 2) for x in income], "other_income": [round(x, 2) for x in other_in],
        "vat_paid": [round(x, 2) for x in vat_paid], "balance": bal, "categories": categories,
        "uncategorised": sorted([[k, round(v, 2)] for k, v in uncategorised.items()], key=lambda kv: -kv[1])[:10],
        "periods": periods, "plan": plan, "tax": taxr, "unmatched": meta.get("unmatched", []),
        "forecast": {"steady_monthly_revenue": steady_rev, "eff_tax": round(eff_tax, 4), "FY2": fc_fy2, "FY3": fc_fy3,
                     "avg_monthly_operating_cash": round(avg_ops, 2), "vat_quarter_estimate": vat_due},
    }
    tpl = (ROOT / "dashboard/template.html").read_text(encoding="utf-8")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tpl.replace("/*__DATA__*/null", blob), encoding="utf-8")
    print(f"wrote {out}  ({len(txs)} transactions, {len(categories)} categories, months {months[0]}..{months[-1]})")
    if uncategorised:
        print("uncategorised:", ", ".join(k for k, _ in data["uncategorised"]))


if __name__ == "__main__":
    main()
