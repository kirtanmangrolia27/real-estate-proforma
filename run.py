"""Multifamily value-add acquisition model.   python run.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from re_model.proforma import load, run, sensitivity

d = load("config/deal.json")
r = run(d)
m, w = r["metrics"], r["waterfall"]
print(d["property"])
print("\nOperating pro forma ($)\n" + r["cashflow"].round(0).to_string())
print("\nDebt schedule ($)\n" + r["debt"].round(0).to_string())
print("\nDeal metrics")
for k, v in m.items():
    print(f"  {k:40s} {v:14,.0f}" if abs(v) > 100 else f"  {k:40s} {v:14.2%}" if "IRR" in k or "cap" in k or "yield" in k.lower() or "cash-on" in k else f"  {k:40s} {v:14.2f}")
print("\nLP/GP waterfall (90/10 equity, 8% pref, promote 20% > 8%, 30% > 12%, 40% > 15%)")
for k in ["LP IRR", "GP IRR", "LP multiple", "GP multiple", "GP share of profit"]:
    print(f"  {k:20s} {w[k]:8.2%}" if "IRR" in k or "share" in k else f"  {k:20s} {w[k]:8.2f}x")
sens = sensitivity(d, [0.0525, 0.055, 0.0575, 0.06, 0.0625], [0.01, 0.02, 0.03, 0.04, 0.05])
print("\nLevered IRR: exit cap (rows) vs rent growth (cols)\n" + (sens * 100).round(1).to_string())

with pd.ExcelWriter("output/re_proforma.xlsx", engine="openpyxl") as xw:
    pd.Series(m).to_frame("value").to_excel(xw, sheet_name="Deal metrics")
    r["cashflow"].to_excel(xw, sheet_name="Operating pro forma"); r["debt"].to_excel(xw, sheet_name="Debt schedule")
    pd.DataFrame({"Unlevered": r["unlevered"], "Levered": r["levered"], "LP": w["LP cash flows"], "GP": w["GP cash flows"]},
                 index=[f"Year {i}" for i in range(len(r["levered"]))]).T.to_excel(xw, sheet_name="Cash flows & waterfall")
    sens.to_excel(xw, sheet_name="IRR sensitivity")
    for ws in xw.book.worksheets:
        ws.column_dimensions["A"].width = 40
        for row in ws.iter_rows(min_row=2):
            for c in row[1:]:
                if isinstance(c.value, float):
                    c.number_format = "0.00%" if abs(c.value) < 1 else "#,##0;(#,##0)"
cf = r["cashflow"]
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.bar(cf.columns[:-1], cf.loc["NOI"].iloc[:-1] / 1e6, color="#1F3864", label="NOI")
ax.plot(cf.columns[:-1], -r["debt"].loc["Debt service"] / -1e6, "o-", color="#C55A11", label="Debt service")
ax.set_ylabel("$mm"); ax.set_title("NOI vs debt service"); ax.legend(); fig.tight_layout(); fig.savefig("output/noi_debt.png", dpi=150)
print("\nWrote output/re_proforma.xlsx and output/noi_debt.png")
