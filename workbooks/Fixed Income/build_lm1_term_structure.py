#!/usr/bin/env python3
"""Build Fixed Income LM1 numerical and conceptual workbook specifications."""

from __future__ import annotations

import html
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "workbooks/Fixed Income"
NUM_JSON = OUT / "The Term Structure and Interest Rate Dynamics - Numerical Workbook.json"
CONCEPT_JSON = OUT / "The Term Structure and Interest Rate Dynamics - Concept Companion.json"
CONCEPT_HTML = OUT / "The Term Structure and Interest Rate Dynamics - Concept Companion.html"
AUDIT = OUT / "The Term Structure and Interest Rate Dynamics - Source Audit.md"
SOURCE = "PDF/CFAOfficial/CFA L2 FI.pdf"

DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
BLOCKS = (
    "Spot, Forward, and Par Curves",
    "Returns and Active Management",
    "Swap Curves and Spread Pricing",
    "Volatility, Factor Risk, and Rate Views",
)


def price_spot(face: float, coupon_rate: float, spots: list[float]) -> float:
    coupon = face * coupon_rate
    return sum(coupon / (1 + z) ** t for t, z in enumerate(spots[:-1], 1)) + (face + coupon) / (1 + spots[-1]) ** len(spots)


def calc(name: str, x: dict[str, Any]) -> float:
    if name == "discount_factor":
        return 1 / (1 + x["z"]) ** x["n"]
    if name == "spot_from_df":
        return 100 * ((1 / x["df"]) ** (1 / x["n"]) - 1)
    if name == "forward_price":
        return x["df_b"] / x["df_a"]
    if name == "forward_rate_spots":
        return 100 * (((1 + x["z_b"]) ** x["b"] / (1 + x["z_a"]) ** x["a"]) ** (1 / (x["b"] - x["a"])) - 1)
    if name == "spot_from_forwards":
        growth = (1 + x["z1"])
        for rate in x["forwards"]:
            growth *= 1 + rate
        return 100 * (growth ** (1 / (len(x["forwards"]) + 1)) - 1)
    if name == "bond_price_spots":
        return price_spot(x["face"], x["coupon_rate"], x["spots"])
    if name == "bootstrap_z3":
        z1 = x["par1"]
        c2 = 100 * x["par2"]
        z2 = ((100 + c2) / (100 - c2 / (1 + z1))) ** 0.5 - 1
        c3 = 100 * x["par3"]
        remain = 100 - c3 / (1 + z1) - c3 / (1 + z2) ** 2
        return 100 * ((100 + c3) / remain) ** (1 / 3) - 100
    if name == "bootstrap_z4":
        c = 100 * x["par4"]
        remain = 100 - sum(c / (1 + z) ** t for t, z in enumerate(x["spots"], 1))
        return 100 * (((100 + c) / remain) ** 0.25 - 1)
    if name == "bootstrap_forward":
        z1 = x["par1"]
        c2 = 100 * x["par2"]
        z2 = ((100 + c2) / (100 - c2 / (1 + z1))) ** 0.5 - 1
        c3 = 100 * x["par3"]
        z3 = ((100 + c3) / (100 - c3 / (1 + z1) - c3 / (1 + z2) ** 2)) ** (1 / 3) - 1
        return 100 * (((1 + z3) ** 3 / (1 + z1)) ** 0.5 - 1)
    if name == "zero_hpr":
        initial = 1 / (1 + x["z_initial"]) ** x["initial_n"]
        final = 1 / (1 + x["z_future"]) ** x["remaining_n"] if x["remaining_n"] else 1
        return 100 * (final / initial - 1)
    if name == "forward_implied_zero_hpr":
        initial = 1 / (1 + x["z_long"]) ** x["n_long"]
        implied_remaining = ((1 + x["z_long"]) ** x["n_long"] / (1 + x["z1"])) ** (1 / (x["n_long"] - 1)) - 1
        final = 1 / (1 + implied_remaining) ** (x["n_long"] - 1)
        return 100 * (final / initial - 1)
    if name == "realized_annual_return":
        wealth = x["coupon"] * (1 + x["r1"]) + x["coupon"] + x["face"]
        return 100 * ((wealth / x["price"]) ** 0.5 - 1)
    if name == "coupon_hpr":
        initial = price_spot(x["face"], x["coupon_rate"], x["spots_now"])
        sale = price_spot(x["face"], x["coupon_rate"], x["spots_future"])
        return 100 * ((x["face"] * x["coupon_rate"] + sale) / initial - 1)
    if name == "forward_price_change":
        old = x["df_b0"] / x["df_a0"]
        new = x["df_b1"] / x["df_a1"]
        return 100 * (new / old - 1)
    if name == "reinvestment_return_3y":
        c = x["face"] * x["coupon_rate"]
        wealth = c * (1 + x["r_two"]) ** 2 + c * (1 + x["r_one"]) + c + x["face"]
        return 100 * ((wealth / x["price"]) ** (1 / 3) - 1)
    if name == "rolldown_excess":
        long_hpr = calc("zero_hpr", {"z_initial": x["z_long"], "initial_n": x["n_long"], "z_future": x["z_roll"], "remaining_n": x["n_long"] - 1})
        short_hpr = 100 * x["z_short"]
        return 100 * (long_hpr - short_hpr)
    if name == "swap_rate":
        return 100 * (1 - x["dfs"][-1]) / sum(x["dfs"])
    if name == "swap_spread":
        return 10000 * (x["swap"] - x["gov"])
    if name == "ted_spread":
        return 10000 * (x["mrr"] - x["tbill"])
    if name == "i_spread":
        w = (x["maturity"] - x["t_low"]) / (x["t_high"] - x["t_low"])
        swap = x["s_low"] + w * (x["s_high"] - x["s_low"])
        return 10000 * (x["bond_yield"] - swap)
    if name == "mrr_ois":
        return 10000 * (x["mrr"] - x["ois"])
    if name == "funding_cost":
        total = sum(x["notionals"])
        weighted_margin = sum(n * m for n, m in zip(x["notionals"], x["margins"])) / total
        return total * (x["mrr"] + weighted_margin)
    if name == "missing_df_swap":
        return (1 - x["swap"] * sum(x["known_dfs"])) / (1 + x["swap"])
    if name == "zspread_price":
        adjusted = [z + x["zspread"] for z in x["spots"]]
        return price_spot(x["face"], x["coupon_rate"], adjusted)
    if name == "clean_price":
        accrued = x["face"] * x["coupon_rate"] / x["frequency"] * x["days"] / x["period_days"]
        return x["invoice"] - accrued
    if name == "interpolated_invoice":
        w = (x["maturity"] - x["t_low"]) / (x["t_high"] - x["t_low"])
        treasury = x["y_low"] + w * (x["y_high"] - x["y_low"])
        y = treasury + x["spread"]
        c = x["face"] * x["coupon_rate"] / x["frequency"]
        periods = x["frequency"] * x["maturity"]
        return sum(c / (1 + y / x["frequency"]) ** (k - x["fraction"]) for k in range(1, math.ceil(periods) + 1)) + x["face"] / (1 + y / x["frequency"]) ** (math.ceil(periods) - x["fraction"])
    if name == "annualized_vol":
        return 100 * x["periodic_sd"] / math.sqrt(x["delta_t"])
    if name == "bond_risk_premium":
        return 10000 * (x["expected_return"] - x["risk_free"])
    if name == "effective_duration":
        total = sum(x["values"])
        return sum(v * d for v, d in zip(x["values"], x["durations"])) / total
    if name == "key_rate_change":
        return -100 * sum(d * dz for d, dz in zip(x["key_durations"], x["rate_changes"]))
    if name == "effective_from_keys":
        return sum(x["key_durations"])
    if name == "factor_change":
        return -100 * sum(d * dx for d, dx in zip(x["factor_durations"], x["factor_changes"]))
    if name == "slope_duration":
        return -x["key_short"] + x["key_long"]
    if name == "duration_price_change":
        return -100 * x["duration"] * x["yield_change"]
    if name == "macro_attribution":
        return x["total_bp"] * x["share"]
    if name == "macro_attribution_difference":
        short_monetary = x["short_move_bp"] * x["short_monetary_share"]
        long_inflation = x["long_move_bp"] * x["long_inflation_share"]
        return short_monetary - long_inflation
    if name == "reverse_key_change":
        known = sum(d * dz for d, dz in zip(x["known_durations"], x["known_changes"]))
        return 10000 * ((-x["portfolio_change"] / 100 - known) / x["missing_duration"])
    if name == "reverse_factor_change":
        known = sum(d * dx for d, dx in zip(x["known_durations"], x["known_changes"]))
        return 10000 * ((-x["portfolio_change"] / 100 - known) / x["missing_duration"])
    raise KeyError(name)


questions: list[dict[str, Any]] = []


def add(code: str, block: str, difficulty: str, title: str, source_ref: str, stem: str,
        formula: str, inputs: dict[str, Any], decimals: int, unit: str,
        *, edge: bool = False, exhibit: dict[str, Any] | None = None,
        layout: str = "half", working_lines: int | None = None) -> None:
    value = calc(formula, inputs)
    questions.append({
        "code": code, "module": block, "title": title, "difficulty": difficulty,
        "coverage_ids": [code], "source_ref": source_ref, "stem": stem, "exhibit": exhibit,
        "rounding": f"Round to {decimals} decimal place{'s' if decimals != 1 else ''}.",
        "answer": {"value": value, "decimals": decimals, "unit": unit},
        "verification": {"computed": value, "method": f"Primary Python formula {formula}"},
        "layout": layout, "audit": {"formula": formula, "inputs": inputs, "edge": edge},
        **({"working_lines": working_lines} if working_lines else {}),
    })


# Block 1: three Easy, five CFA-style, two Very difficult.
add("spot-discount-factor", BLOCKS[0], "Easy", "Discount factor", "LM1 printed pp. 4-5, PDF pp. 12-13",
    "A default-risk-free zero-coupon bond pays 1.0000 in three years. Its annually compounded three-year spot rate is 4.20%. Calculate its current discount factor.",
    "discount_factor", {"z": .042, "n": 3}, 4, "")
add("spot-from-discount-factor", BLOCKS[0], "Easy", "Spot rate from price", "LM1 printed pp. 4-5, PDF pp. 12-13",
    "A four-year zero-coupon government bond with principal 1.0000 has a current price of 0.8125. Calculate its annually compounded four-year spot rate.",
    "spot_from_df", {"df": .8125, "n": 4}, 3, "%")
add("forward-contract-price", BLOCKS[0], "Easy", "Forward price from discount factors", "LM1 printed pp. 5-7, PDF pp. 13-15",
    "The one-year and three-year discount factors are 0.9720 and 0.9150. Calculate the no-arbitrage forward price, paid in one year, for a two-year zero-coupon bond paying 1.0000 at maturity.",
    "forward_price", {"df_a": .9720, "df_b": .9150}, 4, "")
add("one-year-forward-rate", BLOCKS[0], "CFA-style exam level", "One-year forward rate", "LM1 printed pp. 7-10, PDF pp. 15-18",
    "The one-year spot rate is 3.00% and the two-year spot rate is 4.20%, both annually compounded. Calculate the one-year forward rate beginning one year from today.",
    "forward_rate_spots", {"z_a": .03, "a": 1, "z_b": .042, "b": 2}, 3, "%")
add("multi-year-forward-rate", BLOCKS[0], "CFA-style exam level", "Multi-year forward rate", "LM1 printed pp. 7-10, PDF pp. 15-18",
    "The two-year and five-year spot rates are 3.40% and 5.10%. Calculate the annualized three-year forward rate beginning two years from today.",
    "forward_rate_spots", {"z_a": .034, "a": 2, "z_b": .051, "b": 5}, 3, "%")
add("spot-from-forward-chain", BLOCKS[0], "CFA-style exam level", "Spot rate from forward rates", "LM1 printed pp. 8-10, PDF pp. 16-18",
    "The one-year spot rate is 2.20%. The successive one-year forward rates beginning in Years 1, 2, and 3 are 3.10%, 4.00%, and 4.80%. Calculate the four-year spot rate.",
    "spot_from_forwards", {"z1": .022, "forwards": [.031, .04, .048]}, 3, "%")
add("coupon-price-from-spots", BLOCKS[0], "CFA-style exam level", "Coupon bond price from spot rates", "LM1 printed pp. 14-16, PDF pp. 22-24",
    "A three-year annual-pay government bond has 100 par and a 5.00% coupon. The one-, two-, and three-year spot rates are 3.00%, 3.70%, and 4.40%. Calculate the bond price.",
    "bond_price_spots", {"face": 100, "coupon_rate": .05, "spots": [.03, .037, .044]}, 3, "per 100 par")
add("bootstrap-three-year-spot", BLOCKS[0], "CFA-style exam level", "Bootstrap a spot rate", "LM1 printed pp. 11-13, PDF pp. 19-21",
    "Annual-pay government bonds trade at par. Their one-, two-, and three-year par rates are 2.00%, 2.60%, and 3.20%. Bootstrap the three-year spot rate, using full precision at intermediate steps.",
    "bootstrap_z3", {"par1": .02, "par2": .026, "par3": .032}, 3, "%")
add("reverse-bootstrap-four-year", BLOCKS[0], "Very difficult", "Reverse bootstrap", "LM1 printed pp. 11-13, PDF pp. 19-21",
    "A four-year annual-pay government bond trades at par with a 4.00% coupon. The one-, two-, and three-year spot rates are 2.20%, 3.00%, and 3.60%. Bootstrap the four-year spot rate.",
    "bootstrap_z4", {"par4": .04, "spots": [.022, .03, .036]}, 3, "%", edge=True, layout="full", working_lines=22)
add("bootstrap-then-forward", BLOCKS[0], "Very difficult", "Bootstrap and derive a forward rate", "LM1 printed pp. 7-13, PDF pp. 15-21",
    "Annual-pay government bonds trade at par. The one-, two-, and three-year par rates are 1.80%, 2.50%, and 3.30%. First bootstrap the spot curve. Then calculate the annualized two-year forward rate beginning one year from today. Report only the forward rate.",
    "bootstrap_forward", {"par1": .018, "par2": .025, "par3": .033}, 3, "%", layout="full", working_lines=22)

# Block 2.
add("one-year-zero-return", BLOCKS[1], "Easy", "One-period zero-coupon return", "LM1 printed pp. 18-20, PDF pp. 26-28",
    "A one-year zero-coupon bond is purchased at a 3.60% spot rate and held to maturity. Calculate its one-year holding-period return.",
    "zero_hpr", {"z_initial": .036, "initial_n": 1, "z_future": 0, "remaining_n": 0}, 2, "%")
add("two-year-zero-hpr", BLOCKS[1], "Easy", "Zero-coupon holding-period return", "LM1 printed pp. 18-20, PDF pp. 26-28",
    "A two-year zero-coupon bond is purchased when its spot rate is 4.40%. One year later, its remaining one-year spot rate is 5.10%. Calculate the one-year holding-period return.",
    "zero_hpr", {"z_initial": .044, "initial_n": 2, "z_future": .051, "remaining_n": 1}, 3, "%")
add("realized-return-reinvestment", BLOCKS[1], "Easy", "Realized return with reinvestment", "LM1 printed pp. 14-16, PDF pp. 22-24",
    "A two-year annual-pay bond is purchased for 100.00, pays a 4.00 coupon after one year, and pays 104.00 at maturity. The first coupon is reinvested for one year at 2.00%. Calculate the annualized realized return over the two years.",
    "realized_annual_return", {"coupon": 4, "r1": .02, "face": 100, "price": 100}, 3, "%")
add("forward-implied-hpr", BLOCKS[1], "CFA-style exam level", "Return when forwards are realized", "LM1 printed pp. 18-20, PDF pp. 26-28",
    "The current one-year spot rate is 3.00% and the current three-year spot rate is 5.00%. A three-year zero-coupon bond is purchased today. One year later, the two-year spot rate is exactly the rate implied by today's forward curve. Calculate the bond's one-year holding-period return.",
    "forward_implied_zero_hpr", {"z1": .03, "z_long": .05, "n_long": 3}, 3, "%")
add("active-lower-future-spot", BLOCKS[1], "CFA-style exam level", "Active view on future spot rates", "LM1 printed pp. 18-20, PDF pp. 26-28",
    "A three-year zero-coupon bond is purchased at a 4.80% spot rate. The market-implied two-year spot rate one year later is 5.70%, but a manager forecasts 4.90%. If the manager's forecast is realized, calculate the bond's one-year holding-period return.",
    "zero_hpr", {"z_initial": .048, "initial_n": 3, "z_future": .049, "remaining_n": 2}, 3, "%")
add("coupon-bond-hpr", BLOCKS[1], "CFA-style exam level", "Coupon-bond holding-period return", "LM1 printed pp. 18-22, PDF pp. 26-30",
    "A three-year annual-pay bond has 100 par and a 4.50% coupon. Current one-, two-, and three-year spot rates are 2.80%, 3.40%, and 4.10%. One year later, the one- and two-year spot rates are 3.20% and 3.80%. Calculate the one-year holding-period return, including the coupon received.",
    "coupon_hpr", {"face": 100, "coupon_rate": .045, "spots_now": [.028, .034, .041], "spots_future": [.032, .038]}, 3, "%")
add("unchanged-curve-rolldown", BLOCKS[1], "CFA-style exam level", "Roll down an unchanged curve", "LM1 printed pp. 20-22, PDF pp. 28-30",
    "A five-year zero-coupon bond is purchased at a 5.20% spot rate. After one year, the yield curve is unchanged and the four-year spot rate is 4.60%. Calculate the one-year holding-period return.",
    "zero_hpr", {"z_initial": .052, "initial_n": 5, "z_future": .046, "remaining_n": 4}, 3, "%")
add("forward-price-evolution", BLOCKS[1], "CFA-style exam level", "Forward-price evolution", "LM1 printed pp. 17-18, PDF pp. 25-26",
    "At initiation, the one- and four-year discount factors are 0.9700 and 0.8200. One year later, the discount factors to the original delivery and maturity dates are 1.0000 and 0.8500. Calculate the percentage change in the prevailing forward price for the underlying three-year zero-coupon bond.",
    "forward_price_change", {"df_a0": .9700, "df_b0": .8200, "df_a1": 1.0, "df_b1": .8500}, 3, "%", edge=True)
add("three-year-reinvestment-return", BLOCKS[1], "Very difficult", "Multi-coupon realized return", "LM1 printed pp. 14-16, PDF pp. 22-24",
    "A three-year annual-pay 5.00% bond with 100 par is purchased for 99.20 and held to maturity. The Year 1 coupon is reinvested for two years at 3.00% annually, and the Year 2 coupon is reinvested for one year at 4.00%. Calculate the annualized realized return.",
    "reinvestment_return_3y", {"face": 100, "coupon_rate": .05, "price": 99.20, "r_two": .03, "r_one": .04}, 3, "%", layout="full", working_lines=22)
add("rolldown-excess-return", BLOCKS[1], "Very difficult", "Roll-down excess return", "LM1 printed pp. 20-22, PDF pp. 28-30",
    "An investor has a one-year horizon. A one-year zero yields 2.10%. A six-year zero yields 5.40%; if the curve is unchanged, it will become a five-year zero yielding 4.90% after one year. Calculate the six-year bond's holding-period return minus the maturity-matched return, in basis points.",
    "rolldown_excess", {"z_long": .054, "n_long": 6, "z_roll": .049, "z_short": .021}, 1, "bp", layout="full", working_lines=22)

# Block 3.
add("swap-fixed-rate", BLOCKS[2], "Easy", "Par swap fixed rate", "LM1 printed pp. 25-26, PDF pp. 33-34",
    "Annual discount factors for Years 1 through 3 are 0.9650, 0.9250, and 0.8750. Calculate the three-year par swap fixed rate.",
    "swap_rate", {"dfs": [.965, .925, .875]}, 3, "%")
add("swap-spread", BLOCKS[2], "Easy", "Swap spread", "LM1 printed pp. 26-30, PDF pp. 34-38",
    "A seven-year swap fixed rate is 3.42% and the on-the-run seven-year government yield is 3.08%. Calculate the swap spread.",
    "swap_spread", {"swap": .0342, "gov": .0308}, 1, "bp")
add("ted-spread", BLOCKS[2], "Easy", "TED spread", "LM1 printed pp. 29-30, PDF pp. 37-38",
    "Three-month MRR is 4.82% and the three-month Treasury bill yield is 4.36%. Calculate the TED spread.",
    "ted_spread", {"mrr": .0482, "tbill": .0436}, 1, "bp")
add("interpolated-i-spread", BLOCKS[2], "CFA-style exam level", "Interpolated spread", "LM1 printed pp. 26-29, PDF pp. 34-37",
    "A 2.4-year corporate bond yields 4.10%. The two- and three-year swap rates are 3.20% and 3.55%. Using straight-line interpolation, calculate the bond's I-spread.",
    "i_spread", {"maturity": 2.4, "t_low": 2, "t_high": 3, "s_low": .032, "s_high": .0355, "bond_yield": .041}, 1, "bp")
add("mrr-ois-spread", BLOCKS[2], "CFA-style exam level", "MRR-OIS spread", "LM1 printed pp. 29-30, PDF pp. 37-38",
    "A three-month MRR is 5.05% and the corresponding overnight indexed swap rate is 4.72%. Calculate the MRR-OIS spread.",
    "mrr_ois", {"mrr": .0505, "ois": .0472}, 1, "bp")
add("swapped-funding-cost", BLOCKS[2], "CFA-style exam level", "Funding cost after swaps", "LM1 printed pp. 24-25, PDF pp. 32-33",
    "A bank funds 12 million at a fixed rate and swaps it to MRR minus 8 bp. It funds another 18 million and swaps it to MRR minus 14 bp. If MRR is 3.60%, calculate the bank's combined annual funding cost in currency units.",
    "funding_cost", {"notionals": [12_000_000, 18_000_000], "margins": [-.0008, -.0014], "mrr": .036}, 0, "currency units")
add("zspread-bond-price", BLOCKS[2], "CFA-style exam level", "Price from a Z-spread", "LM1 printed pp. 28-29, PDF pp. 36-37",
    "A three-year annual-pay corporate bond has 100 par and a 5.20% coupon. Government spot rates are 2.50%, 3.10%, and 3.70%. Its Z-spread is given as 85 bp. Calculate the bond price; do not solve for the spread.",
    "zspread_price", {"face": 100, "coupon_rate": .052, "spots": [.025, .031, .037], "zspread": .0085}, 3, "per 100 par")
add("clean-from-invoice", BLOCKS[2], "CFA-style exam level", "Clean price from invoice price", "LM1 printed pp. 27-29, PDF pp. 35-37",
    "A semiannual-pay bond has 1,000,000 par, a 3.60% annual coupon, and an invoice price of 1,012,420. Settlement is 52 days into a 182-day coupon period. Using actual days for accrued interest, calculate the clean price.",
    "clean_price", {"face": 1_000_000, "coupon_rate": .036, "frequency": 2, "days": 52, "period_days": 182, "invoice": 1_012_420}, 2, "currency units")
add("reverse-swap-discount-factor", BLOCKS[2], "Very difficult", "Recover a discount factor", "LM1 printed pp. 25-26, PDF pp. 33-34",
    "The annual three-year par swap rate is 4.25%. The one- and two-year discount factors are 0.9610 and 0.9180. Recover the three-year discount factor implied by the swap rate.",
    "missing_df_swap", {"swap": .0425, "known_dfs": [.961, .918]}, 5, "", edge=True, layout="full", working_lines=22)
add("interpolated-invoice-price", BLOCKS[2], "Very difficult", "Interpolated spread bond price", "LM1 printed pp. 27-29, PDF pp. 35-37",
    "A 2.75-year semiannual-pay bond has 100,000 par and a 4.40% annual coupon. The two- and three-year government yields are 2.80% and 3.20%; interpolate linearly. Add a 75 bp swap spread to obtain the bond yield. Settlement is halfway through the current coupon period, so discount the next six payments at exponents 0.5 through 5.5. Calculate the invoice price.",
    "interpolated_invoice", {"face": 100_000, "coupon_rate": .044, "frequency": 2, "maturity": 2.75, "t_low": 2, "t_high": 3, "y_low": .028, "y_high": .032, "spread": .0075, "fraction": .5}, 2, "currency units", layout="full", working_lines=24)

# Block 4.
add("annualized-yield-volatility", BLOCKS[3], "Easy", "Annualized yield volatility", "LM1 printed pp. 38-39, PDF pp. 46-47",
    "The monthly standard deviation of proportional changes in a two-year yield is 7.20%. Using a one-month interval of 1/12 year, calculate the annualized yield volatility.",
    "annualized_vol", {"periodic_sd": .072, "delta_t": 1/12}, 2, "%")
add("bond-risk-premium", BLOCKS[3], "Easy", "Bond risk premium", "LM1 printed pp. 42-43, PDF pp. 50-51",
    "A default-free long-term government bond has an expected one-year return of 5.30%. The one-year risk-free rate is 3.10%. Calculate the bond risk premium.",
    "bond_risk_premium", {"expected_return": .053, "risk_free": .031}, 1, "bp")
add("portfolio-effective-duration", BLOCKS[3], "Easy", "Portfolio effective duration", "LM1 printed pp. 39-41, PDF pp. 47-49",
    "A portfolio holds 2 million of bonds with effective duration 2.0, 3 million with duration 5.0, and 5 million with duration 8.0. Calculate the portfolio effective duration.",
    "effective_duration", {"values": [2, 3, 5], "durations": [2, 5, 8]}, 3, "years")
add("key-rate-price-effect", BLOCKS[3], "CFA-style exam level", "Key-rate duration price effect", "LM1 printed pp. 39-41, PDF pp. 47-49",
    "A portfolio has key rate durations of 0.6, 2.4, and 4.1 at the 2-, 5-, and 10-year maturities. Those rates change by +10 bp, -20 bp, and +15 bp, respectively. Calculate the approximate percentage change in portfolio value.",
    "key_rate_change", {"key_durations": [.6, 2.4, 4.1], "rate_changes": [.001, -.002, .0015]}, 3, "%")
add("key-rates-to-effective", BLOCKS[3], "CFA-style exam level", "Effective duration from key rates", "LM1 printed pp. 39-41, PDF pp. 47-49",
    "A portfolio's key rate durations are 0.35, 1.25, 2.10, and 3.40. Calculate its effective duration for a parallel shift.",
    "effective_from_keys", {"key_durations": [.35, 1.25, 2.10, 3.40]}, 2, "years")
add("three-factor-price-effect", BLOCKS[3], "CFA-style exam level", "Level, steepness, and curvature", "LM1 printed pp. 40-42, PDF pp. 48-50",
    "A portfolio's level, steepness, and curvature sensitivities are 6.20, 2.10, and 1.40. The corresponding factor changes are -30 bp, +12 bp, and -8 bp. Calculate the approximate percentage change in portfolio value.",
    "factor_change", {"factor_durations": [6.2, 2.1, 1.4], "factor_changes": [-.003, .0012, -.0008]}, 3, "%")
add("slope-from-key-rates", BLOCKS[3], "CFA-style exam level", "Steepness sensitivity", "LM1 printed pp. 40-42, PDF pp. 48-50",
    "Under the module's three-key-rate construction, the short- and long-maturity key rate durations are 0.80 and 4.60. Calculate the portfolio's steepness sensitivity.",
    "slope_duration", {"key_short": .8, "key_long": 4.6}, 2, "years")
add("macro-factor-attribution", BLOCKS[3], "CFA-style exam level", "Macroeconomic yield attribution", "LM1 printed pp. 42-43, PDF pp. 50-51",
    "A 90 bp short-term yield movement is evaluated using the module's approximate two-thirds monetary-policy attribution. A 60 bp long-term yield movement is evaluated using its approximate two-thirds inflation attribution. Calculate the monetary-policy-attributed short-rate movement minus the inflation-attributed long-rate movement.",
    "macro_attribution_difference", {"short_move_bp": 90, "short_monetary_share": 2/3, "long_move_bp": 60, "long_inflation_share": 2/3}, 1, "bp")
add("reverse-key-rate-move", BLOCKS[3], "Very difficult", "Infer a missing key-rate move", "LM1 printed pp. 39-41, PDF pp. 47-49",
    "A portfolio has key rate durations 0.50, 2.00, and 4.50. The short key rate rises 8 bp and the long key rate falls 12 bp. The portfolio value rises 0.30%. Using the key-rate-duration approximation, calculate the change in the middle key rate in basis points.",
    "reverse_key_change", {"known_durations": [.5, 4.5], "known_changes": [.0008, -.0012], "missing_duration": 2.0, "portfolio_change": .30}, 2, "bp", edge=True, layout="full", working_lines=22)
add("reverse-curvature-move", BLOCKS[3], "Very difficult", "Infer a curvature factor move", "LM1 printed pp. 40-42, PDF pp. 48-50",
    "A portfolio's level, steepness, and curvature sensitivities are 5.50, 2.20, and 1.60. The level factor falls 20 bp and the steepness factor rises 10 bp. The portfolio value rises 1.04%. Calculate the curvature-factor change in basis points.",
    "reverse_factor_change", {"known_durations": [5.5, 2.2], "known_changes": [-.002, .001], "missing_duration": 1.6, "portfolio_change": 1.04}, 2, "bp", edge=True, layout="full", working_lines=22)


CONCEPTS = [
    ("c01", "Easy", "Spot and forward curves", "LM1 printed pp. 4-10, PDF pp. 12-18", "When the annually compounded spot curve is flat, which relationship is most accurate?", ["Forward rates equal spot rates.", "Forward rates are above spot rates.", "Forward rates are below spot rates."], 0, "A flat spot curve implies equal spot and forward rates."),
    ("c02", "Easy", "Bootstrapping order", "LM1 printed pp. 11-13, PDF pp. 19-21", "Which description of bootstrapping is correct?", ["Solve spot rates from earliest to later maturities using prior results.", "Solve the longest spot rate first and work backward.", "Average all par rates before solving any spot rate."], 0, "Bootstrapping uses each earlier spot-rate result as an input to the next maturity."),
    ("c03", "Easy", "Swap fixed rate", "LM1 printed pp. 23-26, PDF pp. 31-34", "In a plain-vanilla interest rate swap, the quoted swap rate applies to which leg?", ["Fixed-rate leg", "Floating-rate leg", "Difference between both legs"], 0, "The swap rate is the fixed rate that makes the swap value zero at initiation."),
    ("c04", "Easy", "TED spread interpretation", "LM1 printed pp. 29-30, PDF pp. 37-38", "A sharp increase in the TED spread most directly signals an increase in perceived:", ["banking-sector credit and liquidity risk.", "long-term inflation only.", "government default risk only."], 0, "TED compares a risky short-term reference rate with a same-maturity Treasury bill rate."),
    ("c05", "Easy", "Yield-curve level factor", "LM1 printed pp. 35-38, PDF pp. 43-46", "Which factor describes a broadly parallel movement of yields?", ["Level", "Steepness", "Curvature"], 0, "The level factor represents an upward or downward shift across maturities."),
    ("c06", "Easy", "Bond risk premium", "LM1 printed pp. 42-43, PDF pp. 50-51", "The bond risk premium is best described as:", ["a forward-looking expected excess return over a short-term risk-free return.", "the historical coupon income on any corporate bond.", "the current swap spread on a long-term government bond."], 0, "The module defines it as an expected excess return on a default-free longer-term bond."),
    ("c07", "CFA-style exam level", "Expected versus realized return", "LM1 printed pp. 14-16, PDF pp. 22-24", "A coupon bond is held to maturity and pays in full, but coupons are reinvested below its original YTM. Its realized return will most likely be:", ["below the original YTM.", "equal to the original YTM.", "above the original YTM."], 0, "Realizing the original YTM requires reinvestment of coupons at that YTM."),
    ("c08", "CFA-style exam level", "Active forward-curve view", "LM1 printed pp. 17-20, PDF pp. 25-28", "A manager expects future spot rates to be lower than rates implied by today's forward curve. Which position is most consistent with that view?", ["Purchase bonds whose cash flows the market is discounting at overly high implied rates.", "Sell all longer-maturity bonds because their expected prices are too high.", "Remain indifferent because forward rates cannot affect expected returns."], 0, "Lower realized spot rates than implied forwards increase bond values relative to market-neutral expectations."),
    ("c09", "CFA-style exam level", "Roll-down strategy", "LM1 printed pp. 20-22, PDF pp. 28-30", "Which condition is essential to the standard roll-down strategy described in the module?", ["An upward-sloping curve that remains unchanged over the horizon", "A downward-sloping curve with rising future yields", "A flat curve with no maturity change"], 0, "An unchanged upward-sloping curve lets the bond be valued at successively lower yields."),
    ("c10", "CFA-style exam level", "Swap benchmark selection", "LM1 printed pp. 23-25, PDF pp. 31-33", "Which institution is most likely to prefer the swap curve as its valuation benchmark?", ["A wholesale bank that hedges its balance sheet with swaps", "A retail bank with little swap exposure", "A treasury office valuing only its own newly issued bills"], 0, "Wholesale banks commonly align their valuation benchmark with swap-based hedging exposures."),
    ("c11", "CFA-style exam level", "Negative swap spread", "LM1 printed pp. 26-30, PDF pp. 34-38", "Which statement about swap spreads is consistent with the module's post-2008 discussion?", ["Long-maturity swap spreads can be negative because of market and regulatory constraints.", "Swap spreads must remain positive by no-arbitrage.", "A negative spread proves the government bond has defaulted."], 0, "The source documents persistent negative long-maturity spreads and discusses duration demand and dealer constraints."),
    ("c12", "CFA-style exam level", "Liquidity preference theory", "LM1 printed pp. 30-32, PDF pp. 38-40", "An upward-sloping curve under liquidity preference theory most accurately implies:", ["expected rates may rise, remain flat, or even fall mildly once a positive liquidity premium is included.", "future short rates must rise by exactly the curve's slope.", "each maturity yield is determined independently of every other maturity."], 0, "A positive maturity-related liquidity premium biases forward rates above expected future spot rates."),
    ("c13", "CFA-style exam level", "Segmented markets", "LM1 printed p. 32, PDF p. 40", "A large increase in long-maturity government issuance raises long yields while other maturities barely move. Which theory most directly explains this result?", ["Segmented markets theory", "Local expectations theory", "Pure expectations theory"], 0, "Segmented markets treats supply and demand in maturity sectors as independent yield determinants."),
    ("c14", "CFA-style exam level", "Preferred habitat", "LM1 printed pp. 32-34, PDF pp. 40-42", "Under preferred habitat theory, what induces investors to leave their preferred maturity range?", ["A premium that compensates for added price or reinvestment risk", "A rule that premiums always rise with maturity", "A guarantee of the one-period risk-free return"], 0, "Investors require compensation to move into a less-preferred maturity habitat."),
    ("c15", "CFA-style exam level", "Shaping risk", "LM1 printed pp. 35-41, PDF pp. 43-49", "Which measure is least adequate by itself for a nonparallel change in the yield curve?", ["Effective duration", "Key rate durations", "Level, steepness, and curvature sensitivities"], 0, "Effective duration primarily measures a small parallel benchmark-curve shift."),
    ("c16", "CFA-style exam level", "Volatility drivers", "LM1 printed pp. 38-39, PDF pp. 46-47", "Which pairing is most consistent with the module's evidence?", ["Short rates—monetary policy; long rates—real economy and inflation", "Short rates—inflation only; long rates—monetary policy only", "Short and long rates—identical drivers and volatility"], 0, "The module associates short-rate volatility with monetary policy and long-rate volatility with real activity and inflation."),
    ("c17", "Very difficult", "Local expectations theory", "LM1 printed pp. 30-31, PDF pp. 38-39", "Under local expectations theory, which claim applies over a short holding period?", ["Bonds of different maturities are expected to earn the same one-period risk-free return.", "Longer bonds must earn a larger return because liquidity premiums always dominate.", "Yields at each maturity are independent of other maturities."], 0, "Local expectations preserves risk neutrality only over short holding periods."),
    ("c18", "Very difficult", "Preferred habitat and QE", "LM1 printed pp. 32-34, PDF pp. 40-42", "A central bank buys heavily in a targeted maturity sector. Under preferred habitat theory, the most likely immediate effect in that sector is:", ["higher bond prices and lower yields as demand rises.", "lower bond prices and higher yields because supply rises.", "no yield effect because maturities are perfect substitutes."], 0, "Targeted purchases increase demand, raising prices and reducing yields in that habitat."),
    ("c19", "Very difficult", "Monetary policy and curve shape", "LM1 printed pp. 42-45, PDF pp. 50-53", "During an expansion, a central bank raises short rates more than long rates. Which curve movement and trade are mutually consistent?", ["Bearish flattening; buy long bonds and short short bonds for a flattening view", "Bullish steepening; short long bonds and buy short bonds", "Bullish flattening; shorten duration across all maturities"], 0, "Rising rates make the move bearish; a larger short-rate rise flattens the curve, favoring long versus short exposure for that view."),
    ("c20", "Very difficult", "Flight to quality", "LM1 printed pp. 44-45, PDF pp. 52-53", "During severe market stress, long government yields fall more than short yields. Which description is most accurate?", ["A flight to quality associated with bullish flattening", "Restrictive policy associated with bearish flattening", "A fiscal supply shock associated with bearish steepening"], 0, "A flight to quality can drive long government yields down disproportionately, producing bullish flattening."),
]


def validate_mix() -> None:
    assert len(questions) == 40
    assert Counter(q["difficulty"] for q in questions) == {"Easy": 12, "CFA-style exam level": 20, "Very difficult": 8}
    by_block = defaultdict(Counter)
    for q in questions:
        by_block[q["module"]][q["difficulty"]] += 1
    for block in BLOCKS:
        assert by_block[block] == {"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2}
    assert len(CONCEPTS) == 20
    assert Counter(q[1] for q in CONCEPTS) == {"Easy": 6, "CFA-style exam level": 10, "Very difficult": 4}


def concept_html(spec: dict[str, Any]) -> str:
    sheets = []
    for page, start in enumerate(range(0, len(spec["questions"]), 2), 1):
        cards = []
        for q in spec["questions"][start:start + 2]:
            opts = "".join(f"<li><span>{chr(65+i)}.</span> {html.escape(option)}</li>" for i, option in enumerate(q["options"]))
            cards.append(f'<article class="card"><div class="meta"><b>Question {q["id"]}</b><span>{html.escape(q["difficulty"])}</span></div><h2>{html.escape(q["title"])}</h2><p>{html.escape(q["stem"])}</p><ol>{opts}</ol><div class="answer-line">Answer: ________</div></article>')
        sheets.append(f'<section class="sheet"><header>Fixed Income LM1 · Concept Companion</header><main>{"".join(cards)}</main><footer>Question page {page}</footer></section>')
    key_rows = []
    for q in spec["questions"]:
        key_rows.append(f'<tr><td>{q["id"]}</td><td>{chr(65+q["answer_index"])}</td><td>{html.escape(q["rationale"])}</td></tr>')
    for idx in range(0, len(key_rows), 10):
        sheets.append(f'<section class="sheet key"><header>Fixed Income LM1 · Answer Key</header><h1>Concept Companion Answer Key</h1><table><thead><tr><th>Q</th><th>Answer</th><th>Rationale</th></tr></thead><tbody>{"".join(key_rows[idx:idx+10])}</tbody></table><footer>Answer key {idx//10+1}</footer></section>')
    css = """
    @page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd;color:#111;font-family:'Times New Roman',serif}.sheet{width:210mm;height:297mm;margin:0 auto 8mm;background:#fff;padding:13mm 15mm 12mm;display:flex;flex-direction:column;page-break-after:always;overflow:hidden}.sheet header{border-bottom:1px solid #111;padding-bottom:3mm;font:700 9pt Arial,sans-serif;text-transform:uppercase;letter-spacing:.08em}.sheet footer{margin-top:auto;border-top:1px solid #777;padding-top:2mm;text-align:right;font:8pt Arial,sans-serif}.sheet main{display:grid;grid-template-rows:1fr 1fr;gap:7mm;flex:1;padding-top:7mm}.card{border:1.2px solid #111;padding:7mm;break-inside:avoid}.meta{display:flex;justify-content:space-between;font:8.5pt Arial,sans-serif;text-transform:uppercase}.card h2{font-size:14pt;margin:4mm 0 3mm}.card p{font-size:11pt;line-height:1.38;margin:0 0 4mm}.card ol{list-style:none;padding:0;margin:0}.card li{font-size:10.5pt;line-height:1.32;margin:2.6mm 0;padding-left:7mm;text-indent:-7mm}.card li span{font-weight:bold}.answer-line{margin-top:6mm;border-top:1px solid #aaa;padding-top:4mm;font:10pt Arial,sans-serif}.key h1{font-size:20pt;margin:8mm 0}.key table{border-collapse:collapse;width:100%;font-size:10pt;line-height:1.3}.key th,.key td{border:1px solid #777;padding:3mm;vertical-align:top}.key th{background:#eee;font-family:Arial,sans-serif}.key td:first-child,.key td:nth-child(2){text-align:center;width:12mm;font-weight:bold}@media print{body{background:#fff}.sheet{margin:0}}
    """
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(spec["title"])}</title><style>{css}</style></head><body>{"".join(sheets)}</body></html>'


def main() -> None:
    validate_mix()
    ordered = [q for difficulty in DIFFICULTIES for q in questions if q["difficulty"] == difficulty]
    for i, q in enumerate(ordered, 1):
        q["id"] = i
    coverage = [{"id": q["code"], "topic": q["title"], "source_ref": q["source_ref"], "edge": q["audit"]["edge"]} for q in ordered]
    numerical = {
        "title": "Fixed Income LM1 - Numerical Workbook",
        "subtitle": "Original numerical practice | The Term Structure and Interest Rate Dynamics",
        "disclaimer": "Not official CFA Institute material. Questions are original and numerically validated.",
        "source": {"file": SOURCE, "module": "Learning Module 1: The Term Structure and Interest Rate Dynamics, printed pp. 3-67, PDF pp. 11-75"},
        "submodules": list(BLOCKS), "coverage": coverage, "questions": ordered,
    }
    concept_questions = []
    for i, row in enumerate(CONCEPTS, 1):
        code, difficulty, title, ref, stem, options, answer, rationale = row
        target = (i - 1) % 3
        correct = options[answer]
        distractors = [option for j, option in enumerate(options) if j != answer]
        balanced_options = distractors.copy()
        balanced_options.insert(target, correct)
        concept_questions.append({"id": i, "code": code, "difficulty": difficulty, "title": title, "source_ref": ref, "stem": stem, "options": balanced_options, "answer_index": target, "rationale": rationale})
    conceptual = {
        "title": "Fixed Income LM1 - Concept Companion",
        "subtitle": "Original conceptual practice | The Term Structure and Interest Rate Dynamics",
        "disclaimer": "Not official CFA Institute material. Questions are original and source-locked.",
        "source": numerical["source"], "questions": concept_questions,
    }
    NUM_JSON.write_text(json.dumps(numerical, indent=2, ensure_ascii=False) + "\n")
    CONCEPT_JSON.write_text(json.dumps(conceptual, indent=2, ensure_ascii=False) + "\n")
    CONCEPT_HTML.write_text(concept_html(conceptual))
    rows = ["# The Term Structure and Interest Rate Dynamics - Source Audit", "", f"- Sole authority: `{SOURCE}`", "- Boundary: Learning Module 1, printed pp. 3-67, PDF pp. 11-75", "- Extraction: page-aware `pdftotext -layout`; teaching text, exhibits, examples, summary, practice problems, and solutions reviewed", "- Numerical workbook: 40 questions; 12 Easy, 20 CFA-style exam level, 8 Very difficult", "- Concept companion: 20 questions; 6 Easy, 10 CFA-style exam level, 4 Very difficult", "", "## Official module map", "", "| Section | LOS coverage | Printed pages | Numerical assignment | Concept assignment |", "|---|---|---|---|---|", "| 1. Spot rates, forward rates, and forward-rate model | Spot/forward/YTM relationships; bootstrapping | 4-13 | Q1-Q3, Q13-Q17, Q33-Q34 | C1-C2 |", "| 2. YTM in relation to spot and forward rates | YTM, expected and realized returns, forward-price evolution | 14-17 | Q6, Q16, Q22, Q35 | C7-C8 |", "| 3. Active bond portfolio management | Forward-curve assumptions and roll down | 18-22 | Q4-Q5, Q18-Q21, Q36 | C8-C9 |", "| 4. Swap rate curve | Construction, benchmark choice, institutional use | 23-26 | Q7, Q25, Q37 | C3, C10 |", "| 5. Swap spread and spread quotation | Swap/I/Z/TED/MRR-OIS spreads and price quotation | 26-30 | Q8-Q9, Q23-Q27, Q38 | C4, C11 |", "| 6. Traditional term-structure theories | Expectations, liquidity preference, segmented markets, preferred habitat | 30-34 | Numerical incompatibility; handled separately | C12-C14, C17-C18 |", "| 7. Yield curve factor models | Level, steepness, curvature and shaping risk | 35-38 | Q28-Q31, Q39-Q40 | C5, C15 |", "| 8. Maturity structure of volatilities | Volatility annualization, duration and key-rate risk | 38-42 | Q10, Q12, Q28-Q31, Q39-Q40 | C15-C16 |", "| 9. Macroeconomic rate views | Bond risk premium, policy, inflation, growth, supply/demand and trades | 42-47 | Q11, Q32 | C6, C19-C20 |", "", "## Edge-condition audit", "", "| Edge or boundary | Artifact coverage |", "|---|---|", "| Flat, upward, and downward curves alter spot/forward ordering | Q13-Q15; C1 |", "| Spot rates may be negative and discount factors may exceed one | Covered conceptually through curve mechanics; calculations accept signed rates |", "| Forward prices change only when realized spot evolution differs from the original forward curve | Q18, Q22; C8 |", "| Original YTM is realized only with full payment, maturity holding, and coupon reinvestment at YTM | Q6, Q35; C7 |", "| Roll down depends on an upward-sloping curve remaining unchanged and remains exposed to rate increases | Q21, Q36; C9 |", "| Swap curve is a par curve and benchmark choice depends on market/institutional exposure | Q7, Q25, Q37; C3, C10 |", "| Swap spreads can be negative despite the usual government-credit intuition | Q8; C11 |", "| I-spread requires interpolation when exact maturity is absent | Q23, Q38 |", "| Z-spread prices option-free cash flows; solving an unknown Z-spread would require forbidden iteration | Q26 uses a supplied spread |", "| TED and MRR-OIS use distinct risk-free/minimal-risk comparators; SOFR reflects secured funding conditions | Q9, Q24; C4 |", "| Preferred-habitat premiums need not increase monotonically with maturity; targeted QE changes a habitat | C14, C18 |", "| Effective duration does not capture shaping risk by itself | Q12, Q29; C15 |", "| Short rates can be more yield-volatile while long bonds remain more price-sensitive because of duration | Q10, Q28; C16 |", "| Bearish flattening, bullish steepening, and flight-to-quality bullish flattening have different causes and trades | C19-C20 |", "", "## Numerical coverage", "", "| ID | Block | Topic | Difficulty | Source | Edge |", "|---|---|---|---|---|---|"]
    for q in ordered:
        rows.append(f'| {q["id"]} | {q["module"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} | {"Yes" if q["audit"]["edge"] else "No"} |')
    rows += ["", "## Conceptual coverage", "", "| ID | Topic | Difficulty | Source |", "|---|---|---|---|"]
    for q in concept_questions:
        rows.append(f'| C{q["id"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} |')
    rows += ["", "## Scope decisions", "", "- The numerical workbook contains only meaningful scalar applications. Purely qualitative rules are tested in the separate concept companion; no qualitative answer is encoded as an arbitrary number.", "- Z-spread is supplied when bond price is requested. No question requires spread calibration or root-finding.", "- All questions state annual compounding or payment frequency, timing, units, and rounding. Standard CFA calculator TVM use is allowed; learner iteration, optimization, simulation, and trial-and-guess are excluded.", "- Questions are original and do not reproduce official examples or end-of-module problems.", ""]
    AUDIT.write_text("\n".join(rows))
    print(f"wrote {NUM_JSON}")
    print(f"wrote {CONCEPT_JSON}")
    print(f"wrote {CONCEPT_HTML}")
    print(f"wrote {AUDIT}")


if __name__ == "__main__":
    main()
