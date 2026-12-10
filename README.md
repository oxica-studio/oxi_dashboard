# oxi_dashboard

A self-contained finance dashboard for a small Belgian BV, built from the books in
*Die van de boekhouding* and the company's founding financial plan. One command turns the
exported data into a single HTML file with four tabs:

1. **Expenses** – bank spending per category (AI tools, restaurants, car, telecom, …) per month,
   with the change against the previous month and the same month a year earlier, plus the
   ledger view (excl. VAT) grouped like the business plan.
2. **Profit & dividend** – profit per closed period, a forecast for the current financial year and
   a dividend calculator: ordinary dividend (30%), VVPR-bis (20% / 18%) and the liquidation reserve
   (10% + 9.8%), with the rate per profit year.
3. **Business plan** – plan vs actual and a "steady income" forecast for revenue, costs, profit and cash.
4. **Savings** – ranked ideas with an estimated yearly effect, computed from the transactions.

## Privacy: real data never goes in this repository

This repository is **public**. Everything with real figures lives in `data/private/`, which is
git-ignored, and so is the built output in `dist/`. Personal categorisation rules (your own name,
family transfers, client names) go in `data/private/categories.local.json`, not in `config/`.
`sample/` holds a fully synthetic dataset so the build can be tried without real data.

## Build

```bash
python3 dashboard/build.py                       # real data -> dist/dashboard.html
python3 sample/make_sample.py                    # regenerate synthetic sample
python3 dashboard/build.py --data sample --out dist/sample.html --today 2027-06-20
```

No dependencies beyond Python 3.9+. Open the HTML file in any browser.

## Refreshing the data

The data comes from the *Die van de boekhouding* MCP connector. Ask Claude (with the connector
enabled) to refresh `data/private/`:

| File | Connector call |
|---|---|
| `transactions.json` | `list_bank_transactions` (limit 500, all pages) – saved as returned |
| `ledger.json` | `list_account_balances` for each closed period from `list_fiscal_periods`; P&L accounts only, `{account_number: balance}` |
| `meta.json` | `list_bank_accounts` balance, `list_unmatched_transactions` |
| `business_plan.json` | figures from the financial plan (one-off) |

## Layout

```
config/categories.json   generic categorisation rules (regex, first match wins)
config/ledger_map.json   chart-of-accounts prefix -> business-plan cost category
config/tax_rules.json    Belgian rates used by the profit tab, with sources
dashboard/build.py       aggregates the data and embeds it in the template
dashboard/template.html  the dashboard (vanilla JS + SVG, no external scripts)
sample/                  synthetic data + generator
```

## Assumptions worth knowing

- Bank amounts include VAT; ledger and plan amounts exclude it. Revenue from the bank is divided by 1.21.
- The forecast keeps revenue at the average of the last six full months and costs at the pace of the
  latest closed quarter (×4), with corporate tax at the effective rate of the first year.
- Tax rules were checked on 2026-12-10 (see `config/tax_rules.json`). Not tax advice: confirm with
  your accountant before acting.
