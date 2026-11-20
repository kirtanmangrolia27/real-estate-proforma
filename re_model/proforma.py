"""Multifamily acquisition model: rent roll -> NOI -> debt -> levered/unlevered returns -> LP/GP waterfall."""
import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd


def load(path):
    return json.loads(Path(path).read_text())


def irr(cfs, lo=-0.99, hi=5.0):
    f = lambda r: sum(c / (1 + r) ** t for t, c in enumerate(cfs))
    if f(lo) * f(hi) > 0:
        return np.nan
    for _ in range(300):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    return m


def pmt(rate, n, pv):
    return pv * rate / (1 - (1 + rate) ** -n)


def stabilized_noi_y1(d):
    """Year-1 NOI used to set the purchase price at the going-in cap rate (price-tax is circular, so solve it)."""
    units = sum(u["units"] for u in d["unit_mix"])
    gpr = sum(u["units"] * u["monthly_rent"] * 12 for u in d["unit_mix"])
    egi = gpr * (1 - d["vacancy"][0] - d["concessions_bad_debt"]) + d["other_income_per_unit_month"] * 12 * units * (1 - d["vacancy"][0])
    opex_ex_tax = d["opex_per_unit_year"] * units + d["management_fee_pct_egi"] * egi
    # price = NOI / cap  and  NOI = egi - opex_ex_tax - tax_rate * price  ->  price = (egi - opex_ex_tax) / (cap + tax_rate)
    price = (egi - opex_ex_tax) / (d["purchase_cap_rate"] + d["property_tax_pct_price"])
    return price


def run(d: dict) -> dict:
    n = d["hold_years"]
    units = sum(u["units"] for u in d["unit_mix"])
    price = stabilized_noi_y1(d)
    tax = price * d["property_tax_pct_price"]
    reno = d["renovation"]
    reno_cum = np.cumsum(reno["units_per_year"])
    rows = []
    rent_idx = 1.0
    for y in range(n + 1):                                   # year n+1 NOI is needed for the exit valuation
        if y > 0:
            rent_idx *= 1 + d["rent_growth"][y]
        gpr = sum(u["units"] * u["monthly_rent"] * 12 for u in d["unit_mix"]) * rent_idx
        # renovated units earn the premium from the year after renovation, growing with rents
        done = reno_cum[y - 1] if y > 0 else 0
        done = min(done, units)
        reno_income = done * reno["rent_premium_monthly"] * 12 * rent_idx
        vac = d["vacancy"][y]
        egi = (gpr + reno_income) * (1 - vac - d["concessions_bad_debt"]) + d["other_income_per_unit_month"] * 12 * units * (1 - vac) * rent_idx
        opex = d["opex_per_unit_year"] * units * (1 + d["opex_growth"]) ** y
        mgmt = d["management_fee_pct_egi"] * egi
        ptax = tax * (1.02) ** y
        noi = egi - opex - mgmt - ptax
        reserve = d["capex_reserve_per_unit_year"] * units * (1 + d["opex_growth"]) ** y
        reno_cost = reno["units_per_year"][y] * reno["cost_per_unit"] if y < len(reno["units_per_year"]) and y < n else 0
        rows.append({"Gross potential rent": gpr + reno_income, "Effective gross income": egi, "Operating expenses": -opex,
                     "Management fee": -mgmt, "Property taxes": -ptax, "NOI": noi, "Capex reserve": -reserve,
                     "Renovation capex": -reno_cost, "Cash flow before debt": noi - reserve - reno_cost,
                     "Renovated units (cumulative)": done})
    cf = pd.DataFrame(rows, index=[f"Year {i+1}" for i in range(n + 1)]).T

    L = d["loan"]
    loan = price * L["ltv"]
    sched, bal = [], loan
    for y in range(n):
        interest = bal * L["rate"]
        if y < L["io_years"]:
            ds, prin = interest, 0.0
        else:
            ds = pmt(L["rate"] / 12, L["amort_years"] * 12, loan) * 12   # level amortizing payment, annualized
            prin = ds - interest
        sched.append({"Beginning balance": bal, "Interest": interest, "Principal": prin, "Debt service": ds, "Ending balance": bal - prin})
        bal -= prin
    debt = pd.DataFrame(sched, index=cf.columns[:n]).T

    exit_value = cf.loc["NOI", f"Year {n+1}"] / d["exit_cap_rate"]
    net_sale = exit_value * (1 - d["selling_costs_pct"])
    closing = price * d["closing_costs_pct"]
    total_cost = price + closing
    equity = total_cost + loan * L["origination_fee_pct"] - loan
    cfbd = cf.loc["Cash flow before debt"].iloc[:n].values
    unlev = [-total_cost] + list(cfbd[:-1]) + [cfbd[-1] + net_sale]
    lev_ops = cfbd - debt.loc["Debt service"].values
    lev = [-equity] + list(lev_ops[:-1]) + [lev_ops[-1] + net_sale - debt.loc["Ending balance"].iloc[-1]]
    metrics = {
        "Purchase price": price, "Price per unit": price / units, "Going-in cap rate": cf.loc["NOI", "Year 1"] / price,
        "Loan amount": loan, "Equity required": equity, "Exit value": exit_value, "Exit price per unit": exit_value / units,
        "Unlevered IRR": irr(unlev), "Levered IRR": irr(lev), "Equity multiple": sum(c for c in lev[1:]) / equity,
        "Avg cash-on-cash": float(np.mean(lev_ops / equity)),
        "Min DSCR": float((cf.loc["NOI"].iloc[:n].values / debt.loc["Debt service"].values).min()),
        "Year-1 debt yield": cf.loc["NOI", "Year 1"] / loan, "Yield on cost (yr 5 NOI / all-in cost)":
            cf.loc["NOI", f"Year {n}"] / (total_cost + sum(r * reno["cost_per_unit"] for r in reno["units_per_year"])),
    }
    return {"cashflow": cf, "debt": debt, "unlevered": unlev, "levered": lev, "metrics": metrics,
            "waterfall": waterfall(lev, d["waterfall"])}


def waterfall(lev, w):
    """American-style IRR-hurdle waterfall: return of capital + pref pro rata, then GP promote steps up at each IRR tier.
    Implemented by tracking, for each hurdle, the balance LP must receive to hit that IRR."""
    equity = -lev[0]
    dists = lev[1:]
    lp_cap, gp_cap = equity * w["lp_share"], equity * w["gp_share"]
    hurdles = [w["pref"]] + [t["irr_hurdle"] for t in w["tiers"] if t["irr_hurdle"] is not None]
    splits = [0.0] + [t["gp_promote"] for t in w["tiers"]]          # GP promote share above each hurdle
    # balance needed by LP at each hurdle, grown each year
    need = [lp_cap for _ in hurdles]
    lp_tot, gp_tot = [], []
    for c in dists:
        need = [b * (1 + h) for b, h in zip(need, hurdles)]
        lp_y = gp_y = 0.0
        remaining = c
        for k in range(len(hurdles) + 1):
            if remaining <= 1e-12:
                break
            gp_promote = splits[k]
            lp_frac = w["lp_share"] * (1 - gp_promote)              # LP's share of each dollar in this tier
            if k < len(hurdles):
                lp_gap = max(need[k] - 0, 0)
                cash_to_fill = lp_gap / lp_frac if lp_frac > 0 else remaining
                take = min(remaining, cash_to_fill)
            else:
                take = remaining
            lp_amt = take * lp_frac
            lp_y += lp_amt; gp_y += take - lp_amt
            # every LP dollar reduces every outstanding hurdle balance
            need = [max(b - lp_amt, 0) for b in need]
            remaining -= take
        lp_tot.append(lp_y); gp_tot.append(gp_y)
    lp_cf, gp_cf = [-lp_cap] + lp_tot, [-gp_cap] + gp_tot
    return {"LP cash flows": lp_cf, "GP cash flows": gp_cf, "LP IRR": irr(lp_cf), "GP IRR": irr(gp_cf),
            "LP multiple": sum(lp_tot) / lp_cap, "GP multiple": sum(gp_tot) / gp_cap,
            "GP share of profit": (sum(gp_tot) - gp_cap) / (sum(lp_tot) + sum(gp_tot) - equity)}


def sensitivity(d, exit_caps, rent_growths):
    out = pd.DataFrame(index=[f"{c:.2%}" for c in exit_caps], columns=[f"{g:.1%}" for g in rent_growths], dtype=float)
    for c in exit_caps:
        for g in rent_growths:
            x = copy.deepcopy(d); x["exit_cap_rate"] = c; x["rent_growth"] = [g] * len(x["rent_growth"])
            out.loc[f"{c:.2%}", f"{g:.1%}"] = run(x)["metrics"]["Levered IRR"]
    out.index.name, out.columns.name = "Exit cap rate", "Annual rent growth"
    return out
