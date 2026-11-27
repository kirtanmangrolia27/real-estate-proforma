# Real Estate Acquisition Model: Multifamily Value-Add Pro Forma

A 5-year acquisition model for an illustrative 240-unit garden-style multifamily property in the Sun Belt. It includes a renovation program, acquisition debt and an LP/GP equity waterfall with a tiered promote.

## Why it matters
This is the model a real estate private equity analyst builds for every deal: underwrite the rent roll and the business plan, size the debt, and show what the LPs and the sponsor (GP) each earn after the promote. It also shows the key real estate risk. Returns depend about as much on the exit cap rate, which nobody controls, as on executing the business plan.

## Key results (illustrative inputs in `config/deal.json`, run on 2026-11-27)
| Metric | Value |
|---|---|
| Purchase price | $46.5mm ($193.7k per unit) at a 5.50% going-in cap |
| Loan / equity | $27.9mm / $19.6mm |
| Exit value | $59.4mm ($247.6k per unit) |
| Unlevered / levered IRR | 9.31% / 12.58% |
| Equity multiple | 1.78x |
| Average cash-on-cash | 3.52% |
| Minimum DSCR / Year-1 debt yield | 1.47x / 9.17% |
| Yield on cost (Year-5 NOI / all-in cost) | 6.81% |
| **LP IRR / GP IRR** | **11.72% / 19.30%** (1.71x / 2.37x) |

- NOI grows from $2.56mm in Year 1 to $3.31mm in Year 5 as 160 units are renovated.
- The GP puts in 10% of the equity and earns 17.6% of the profit through the promote.
- **Levered IRR ranges from 0.2%** (1% rent growth, 6.25% exit cap) **to 21.7%** (5% growth, 5.25% exit cap). At 3% rent growth, each 25bp of exit-cap expansion costs about 1.7 points of IRR.

| Levered IRR (%) | 1% rent growth | 2% | 3% | 4% | 5% |
|---|---|---|---|---|---|
| 5.25% exit cap | 7.8 | 11.7 | 15.3 | 18.6 | 21.7 |
| 5.50% | 5.9 | 9.9 | 13.5 | 16.9 | 20.0 |
| 5.75% | 3.9 | 8.1 | 11.8 | 15.2 | 18.4 |
| 6.00% | 2.1 | 6.3 | 10.2 | 13.6 | 16.9 |
| 6.25% | 0.2 | 4.6 | 8.5 | 12.1 | 15.4 |

![NOI vs debt service](output/noi_debt.png)

## Methodology
- **Rent roll** by unit type, with rent growth, vacancy, concessions, bad debt and other income.
- **Value-add plan:** 160 units renovated over 3 years at $9,000 per unit for a $140/month rent premium.
- **Expenses:** per-unit operating expenses, a management fee on effective gross income, property tax tied to the purchase price (the price-tax circularity is solved algebraically), and capex reserves.
- **Pricing:** buy at a 5.50% cap rate on Year-1 NOI. Sell at a 5.75% cap on forward (Year-6) NOI, less selling costs.
- **Debt:** 60% LTV at 6.25%, 2 years interest-only, then 30-year amortization, plus an origination fee. DSCR and debt yield are tracked each year.
- **Waterfall:** 90% LP / 10% GP equity, 8% preferred return, then GP promote of 20% / 30% / 40% above 8% / 12% / 15% LP IRR hurdles.

## Project structure
```
run.py                 pro forma, debt, returns, waterfall, sensitivity, outputs
re_model/proforma.py   engine
config/deal.json       illustrative deal inputs
tests/test_re.py       6 tests
output/                re_proforma.xlsx and noi_debt.png
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py     # writes output/re_proforma.xlsx and output/noi_debt.png
pytest -q         # 6 tests
```

## Tech stack
Python 3.11+, NumPy, pandas, matplotlib, openpyxl.

## Limitations and next steps
- The property and market assumptions are illustrative, not a real asset or market comps.
- Annual periods only. Renovation downtime and the lease-up are simplified.
- Next steps: a monthly cash flow model, refinancing scenarios, and rent and cap-rate inputs from market data.
