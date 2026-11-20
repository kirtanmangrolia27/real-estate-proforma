# Real Estate Acquisition Model: Multifamily Value-Add Pro Forma

A 5-year acquisition model for an illustrative 240-unit multifamily property with a renovation program, acquisition debt, and an LP/GP equity waterfall.

```bash
pip install -r requirements.txt
python run.py     # writes output/re_proforma.xlsx and output/noi_debt.png
pytest -q         # 6 tests
```

## What it models
- **Rent roll** by unit type, rent growth, vacancy, concessions and bad debt, other income
- **Value-add:** 160 units renovated over 3 years at $9,000 per unit for a $140/month premium
- **Expenses:** per-unit opex, management fee on EGI, property tax tied to purchase price (the price-tax circularity is solved algebraically), capex reserves
- **Pricing:** purchase at a 5.50% going-in cap on year-1 NOI; exit at a 5.75% cap on forward (year-6) NOI, less selling costs
- **Debt:** 60% LTV, 6.25%, 2 years interest-only then 30-year amortization, origination fee; DSCR and debt yield
- **Returns:** unlevered and levered IRR, equity multiple, cash-on-cash, yield on cost
- **Waterfall:** 90% LP / 10% GP, 8% preferred return, GP promote of 20% / 30% / 40% above 8% / 12% / 15% LP IRR hurdles
- **Sensitivity:** levered IRR across exit cap rate × rent growth

## Results
| Metric | Value |
|---|---|
| Purchase price | $46.5mm ($193.7k / unit) |
| Equity / loan | $19.6mm / $27.9mm |
| Exit value | $59.4mm ($247.6k / unit) |
| Unlevered / levered IRR | 9.3% / 12.6% |
| Equity multiple | 1.78x |
| Min DSCR / year-1 debt yield | 1.47x / 9.2% |
| Yield on cost (yr 5) | 6.8% vs 5.5% going-in cap |
| LP IRR / GP IRR | 11.7% / 19.3% (GP earns 17.6% of profit on 10% of equity) |

IRR ranges from 0.2% (1% rent growth, 6.25% exit cap) to 21.7% (5% growth, 5.25% cap). Every 25bp of exit cap expansion costs ~1.7 points of IRR, so the exit cap assumption matters about as much as the business plan.
