#!/usr/bin/env python3
"""Independently verify Fixed Income LM1 workbook answers and structures."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
NUM = HERE / "The Term Structure and Interest Rate Dynamics - Numerical Workbook.json"
CONCEPT = HERE / "The Term Structure and Interest Rate Dynamics - Concept Companion.json"
NUM_HTML = HERE / "The Term Structure and Interest Rate Dynamics - Numerical Workbook.html"
CONCEPT_HTML = HERE / "The Term Structure and Interest Rate Dynamics - Concept Companion.html"
MIX40 = {"Easy": 12, "CFA-style exam level": 20, "Very difficult": 8}
MIX20 = {"Easy": 6, "CFA-style exam level": 10, "Very difficult": 4}


def pv_bond(face: float, coupon_rate: float, rates: list[float]) -> float:
    cash_coupon = face * coupon_rate
    total = 0.0
    for period, rate in enumerate(rates, 1):
        cash = cash_coupon + (face if period == len(rates) else 0)
        total += cash * (1 + rate) ** (-period)
    return total


def independently_compute(kind: str, a: dict[str, Any]) -> float:
    if kind == "discount_factor": return (1 + a["z"]) ** (-a["n"])
    if kind == "spot_from_df": return ((a["df"] ** (-1 / a["n"])) - 1) * 100
    if kind == "forward_price": return a["df_b"] / a["df_a"]
    if kind == "forward_rate_spots":
        accumulation = (1 + a["z_b"]) ** a["b"] / (1 + a["z_a"]) ** a["a"]
        return (accumulation ** (1 / (a["b"] - a["a"])) - 1) * 100
    if kind == "spot_from_forwards":
        factors = [1 + a["z1"], *(1 + f for f in a["forwards"])]
        return (math.prod(factors) ** (1 / len(factors)) - 1) * 100
    if kind == "bond_price_spots": return pv_bond(a["face"], a["coupon_rate"], a["spots"])
    if kind in {"bootstrap_z3", "bootstrap_forward"}:
        p1, p2, p3 = a["par1"], a["par2"], a["par3"]
        df1 = 1 / (1 + p1)
        df2 = (100 - 100 * p2 * df1) / (100 * (1 + p2))
        df3 = (100 - 100 * p3 * (df1 + df2)) / (100 * (1 + p3))
        z3 = df3 ** (-1/3) - 1
        if kind == "bootstrap_z3": return z3 * 100
        return ((df1 / df3) ** (1/2) - 1) * 100
    if kind == "bootstrap_z4":
        coupon = 100 * a["par4"]
        prior_coupon_pv = sum(coupon * (1 + r) ** (-n) for n, r in enumerate(a["spots"], 1))
        df4 = (100 - prior_coupon_pv) / (100 + coupon)
        return (df4 ** (-0.25) - 1) * 100
    if kind == "zero_hpr":
        buy = (1 + a["z_initial"]) ** (-a["initial_n"])
        sell = 1.0 if a["remaining_n"] == 0 else (1 + a["z_future"]) ** (-a["remaining_n"])
        return (sell / buy - 1) * 100
    if kind == "forward_implied_zero_hpr":
        buy = (1 + a["z_long"]) ** (-a["n_long"])
        forward_accumulation = (1 + a["z_long"]) ** a["n_long"] / (1 + a["z1"])
        future_rate = forward_accumulation ** (1 / (a["n_long"] - 1)) - 1
        sell = (1 + future_rate) ** (-(a["n_long"] - 1))
        return (sell / buy - 1) * 100
    if kind == "realized_annual_return":
        ending = a["coupon"] * (1 + a["r1"]) + a["coupon"] + a["face"]
        return (math.sqrt(ending / a["price"]) - 1) * 100
    if kind == "coupon_hpr":
        buy = pv_bond(a["face"], a["coupon_rate"], a["spots_now"])
        sell = pv_bond(a["face"], a["coupon_rate"], a["spots_future"])
        return ((sell + a["face"] * a["coupon_rate"]) / buy - 1) * 100
    if kind == "forward_price_change":
        return ((a["df_b1"] * a["df_a0"]) / (a["df_a1"] * a["df_b0"]) - 1) * 100
    if kind == "reinvestment_return_3y":
        c = a["face"] * a["coupon_rate"]
        terminal = c * (1 + a["r_two"]) ** 2 + c * (1 + a["r_one"]) + c + a["face"]
        return ((terminal / a["price"]) ** (1/3) - 1) * 100
    if kind == "rolldown_excess":
        buy = (1 + a["z_long"]) ** (-a["n_long"])
        sell = (1 + a["z_roll"]) ** (-(a["n_long"] - 1))
        return (((sell / buy - 1) * 100) - a["z_short"] * 100) * 100
    if kind == "swap_rate": return (1 - a["dfs"][-1]) / math.fsum(a["dfs"]) * 100
    if kind == "swap_spread": return (a["swap"] - a["gov"]) * 10_000
    if kind == "ted_spread": return (a["mrr"] - a["tbill"]) * 10_000
    if kind == "i_spread":
        fraction = (a["maturity"] - a["t_low"]) / (a["t_high"] - a["t_low"])
        benchmark = a["s_low"] * (1 - fraction) + a["s_high"] * fraction
        return (a["bond_yield"] - benchmark) * 10_000
    if kind == "mrr_ois": return (a["mrr"] - a["ois"]) * 10_000
    if kind == "funding_cost":
        return math.fsum(n * (a["mrr"] + margin) for n, margin in zip(a["notionals"], a["margins"]))
    if kind == "missing_df_swap":
        return (1 - a["swap"] * math.fsum(a["known_dfs"])) / (1 + a["swap"])
    if kind == "zspread_price": return pv_bond(a["face"], a["coupon_rate"], [r + a["zspread"] for r in a["spots"]])
    if kind == "clean_price":
        interest = a["face"] * a["coupon_rate"] / a["frequency"] * a["days"] / a["period_days"]
        return a["invoice"] - interest
    if kind == "interpolated_invoice":
        ratio = (a["maturity"] - a["t_low"]) / (a["t_high"] - a["t_low"])
        treasury = a["y_low"] + ratio * (a["y_high"] - a["y_low"])
        periodic_yield = (treasury + a["spread"]) / a["frequency"]
        number = math.ceil(a["frequency"] * a["maturity"])
        coupon = a["face"] * a["coupon_rate"] / a["frequency"]
        pv_coupons = math.fsum(coupon * (1 + periodic_yield) ** (-(n - a["fraction"])) for n in range(1, number + 1))
        pv_principal = a["face"] * (1 + periodic_yield) ** (-(number - a["fraction"]))
        return pv_coupons + pv_principal
    if kind == "annualized_vol": return a["periodic_sd"] / math.sqrt(a["delta_t"]) * 100
    if kind == "bond_risk_premium": return (a["expected_return"] - a["risk_free"]) * 10_000
    if kind == "effective_duration": return sum(v*d for v, d in zip(a["values"], a["durations"])) / sum(a["values"])
    if kind == "key_rate_change": return -sum(d*r for d, r in zip(a["key_durations"], a["rate_changes"])) * 100
    if kind == "effective_from_keys": return math.fsum(a["key_durations"])
    if kind == "factor_change": return -sum(d*f for d, f in zip(a["factor_durations"], a["factor_changes"])) * 100
    if kind == "slope_duration": return a["key_long"] - a["key_short"]
    if kind == "duration_price_change": return -a["duration"] * a["yield_change"] * 100
    if kind == "macro_attribution": return a["total_bp"] * a["share"]
    if kind == "macro_attribution_difference":
        return a["short_move_bp"] * a["short_monetary_share"] - a["long_move_bp"] * a["long_inflation_share"]
    if kind in {"reverse_key_change", "reverse_factor_change"}:
        explained = sum(d*r for d, r in zip(a["known_durations"], a["known_changes"]))
        missing = (-a["portfolio_change"] / 100 - explained) / a["missing_duration"]
        return missing * 10_000
    raise AssertionError(f"No independent implementation for {kind}")


def rounded(value: float, places: int) -> Decimal:
    quantum = Decimal(1).scaleb(-places)
    return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)


def reconstruction(kind: str, a: dict[str, Any], result: float) -> bool:
    if kind == "bootstrap_z3":
        z1 = a["par1"]
        c2 = 100*a["par2"]
        z2 = ((100+c2)/(100-c2/(1+z1)))**.5-1
        c3 = 100*a["par3"]
        price = c3/(1+z1)+c3/(1+z2)**2+(100+c3)/(1+result/100)**3
        return abs(price-100) < 1e-8
    if kind == "bootstrap_z4":
        c = 100*a["par4"]
        price = sum(c/(1+r)**n for n,r in enumerate(a["spots"],1))+(100+c)/(1+result/100)**4
        return abs(price-100) < 1e-8
    if kind == "bootstrap_forward":
        p1,p2,p3=a["par1"],a["par2"],a["par3"]
        df1=1/(1+p1); df2=(100-100*p2*df1)/(100*(1+p2)); df3=(100-100*p3*(df1+df2))/(100*(1+p3))
        return abs(df1*(1+result/100)**-2-df3) < 1e-8
    if kind == "missing_df_swap":
        return abs(a["swap"]*(sum(a["known_dfs"])+result)+result-1) < 1e-10
    if kind == "clean_price":
        accrued=a["face"]*a["coupon_rate"]/a["frequency"]*a["days"]/a["period_days"]
        return abs(result+accrued-a["invoice"]) < 1e-8
    if kind in {"reverse_key_change", "reverse_factor_change"}:
        predicted=-100*(sum(d*r for d,r in zip(a["known_durations"],a["known_changes"]))+a["missing_duration"]*result/10000)
        return abs(predicted-a["portfolio_change"]) < 1e-9
    if kind == "forward_price_change":
        old=a["df_b0"]/a["df_a0"]
        reconstructed=old*(1+result/100)
        return abs(reconstructed-a["df_b1"]/a["df_a1"]) < 1e-10
    if kind == "interpolated_invoice":
        return result > a["face"] * .9 and result < a["face"] * 1.1
    return True


def main() -> None:
    numerical = json.loads(NUM.read_text())
    conceptual = json.loads(CONCEPT.read_text())
    qs = numerical["questions"]
    assert len(qs) == 40
    assert [q["id"] for q in qs] == list(range(1, 41))
    assert Counter(q["difficulty"] for q in qs) == MIX40
    assert set(q["coverage_ids"][0] for q in qs) == {r["id"] for r in numerical["coverage"]}
    by_block = defaultdict(Counter)
    reconstruction_count = 0
    for q in qs:
        by_block[q["module"]][q["difficulty"]] += 1
        value = independently_compute(q["audit"]["formula"], q["audit"]["inputs"])
        expected = q["answer"]["value"]
        places = q["answer"]["decimals"]
        assert math.isfinite(value)
        assert rounded(value, places) == rounded(expected, places), (q["id"], value, expected)
        assert q["rounding"] and re.search(r"calculate|recover|bootstrap|report", q["stem"], re.I)
        assert not re.search(r"trial|guess|iterate|optimi[sz]|simulate|calibrate", q["stem"], re.I)
        if q["audit"]["formula"] in {"bootstrap_z3", "bootstrap_z4", "bootstrap_forward", "missing_df_swap", "clean_price", "reverse_key_change", "reverse_factor_change", "forward_price_change", "interpolated_invoice"}:
            assert reconstruction(q["audit"]["formula"], q["audit"]["inputs"], value), q["id"]
            reconstruction_count += 1
    for counts in by_block.values():
        assert counts == {"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2}
    cqs = conceptual["questions"]
    assert len(cqs) == 20 and [q["id"] for q in cqs] == list(range(1, 21))
    assert Counter(q["difficulty"] for q in cqs) == MIX20
    for q in cqs:
        assert len(q["options"]) == 3 and len(set(q["options"])) == 3
        assert q["answer_index"] in (0, 1, 2)
        assert q["rationale"] and q["source_ref"]
    assert Counter(q["answer_index"] for q in cqs) == {0: 7, 1: 7, 2: 6}
    for path in (NUM_HTML, CONCEPT_HTML):
        document = path.read_text()
        assert "http://" not in document and "https://" not in document
        assert "@page" in document and "A4" in document
    assert NUM_HTML.read_text().count('class="question') >= 40
    assert CONCEPT_HTML.read_text().count('class="card"') == 20
    print(f"PASS: independently verified {len(qs)} numerical answers")
    print(f"PASS: {reconstruction_count} high-risk inverse/reconstruction checks")
    print(f"PASS: numerical difficulty mix {dict(Counter(q['difficulty'] for q in qs))}")
    print(f"PASS: concept companion {len(cqs)} questions with mix {dict(Counter(q['difficulty'] for q in cqs))}")
    print("PASS: both HTML files are self-contained A4 documents")


if __name__ == "__main__":
    main()
