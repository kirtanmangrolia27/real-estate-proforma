import copy
import numpy as np
from re_model.proforma import load, run, waterfall, pmt, irr

D = load("config/deal.json")
W = D["waterfall"]


def test_going_in_cap_rate_matches_input():
    assert abs(run(D)["metrics"]["Going-in cap rate"] - D["purchase_cap_rate"]) < 1e-9


def test_mortgage_payment_amortizes_to_zero():
    bal, p = 1000.0, pmt(0.06 / 12, 360, 1000.0)
    for _ in range(360):
        bal = bal * (1 + 0.06 / 12) - p
    assert abs(bal) < 1e-6


def test_waterfall_conserves_cash():
    r = run(D)
    w = r["waterfall"]
    assert abs(sum(w["LP cash flows"]) + sum(w["GP cash flows"]) - sum(r["levered"])) < 1e-6


def test_below_pref_is_pro_rata():
    lev = [-100, 3, 3, 3, 3, 103]                      # 3% IRR, below 8% pref
    w = waterfall(lev, W)
    assert abs(w["LP IRR"] - w["GP IRR"]) < 1e-6


def test_promote_kicks_in_above_hurdles():
    lev = [-100, 0, 0, 0, 0, 300]                      # ~24.6% deal IRR
    w = waterfall(lev, W)
    assert w["GP IRR"] > irr(lev) > w["LP IRR"]   # GP beats the deal, LP trails it
    assert w["GP share of profit"] > W["gp_share"]


def test_higher_exit_cap_lowers_irr():
    hi = copy.deepcopy(D); hi["exit_cap_rate"] += 0.005
    assert run(hi)["metrics"]["Levered IRR"] < run(D)["metrics"]["Levered IRR"]
