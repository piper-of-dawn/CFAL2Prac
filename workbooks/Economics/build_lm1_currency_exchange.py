#!/usr/bin/env python3
"""Build the Economics LM1 numerical workbook and conceptual companion."""

from __future__ import annotations

import html
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "workbooks/Economics"
NUM_JSON = OUT / "Currency Exchange Rates - Numerical Workbook.json"
CONCEPT_JSON = OUT / "Currency Exchange Rates - Concept Companion.json"
CONCEPT_HTML = OUT / "Currency Exchange Rates - Concept Companion.html"
AUDIT = OUT / "Currency Exchange Rates - Source Audit.md"
SOURCE = "PDF/CFAOfficial/CFA L2 ECON.pdf"

DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
BLOCKS = (
    "Spot Quote Mechanics",
    "Cross Rates and Triangular Arbitrage",
    "Covered Interest Rate Parity",
    "Forward Points and Broken Dates",
    "Forward Contract Mark-to-Market",
    "Uncovered Interest Parity and Forecasts",
    "Purchasing Power Parity and Fair Value",
    "Fisher Relations and Linked Parity Conditions",
    "Carry Trades",
    "External Flows, Policy, and Crisis Metrics",
)
REFS = (
    "LM1 printed pp. 4-8, PDF pp. 10-14",
    "LM1 printed pp. 8-12, PDF pp. 14-18",
    "LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31",
    "LM1 printed pp. 13-16, PDF pp. 19-22",
    "LM1 printed pp. 16-20, PDF pp. 22-26",
    "LM1 printed pp. 21-28, PDF pp. 27-34",
    "LM1 printed pp. 29-32, PDF pp. 35-38",
    "LM1 printed pp. 32-37, PDF pp. 38-43",
    "LM1 printed pp. 37-40, PDF pp. 43-46",
    "LM1 printed pp. 40-63, PDF pp. 46-69",
)


def calc(kind: str, a: dict[str, Any]) -> float:
    if kind == "spread_pips": return (a["offer"] - a["bid"]) * a["scale"]
    if kind == "spread_pct": return (a["offer"] - a["bid"]) / a["mid"] * 100
    if kind == "reciprocal_bid": return 1 / a["offer"]
    if kind == "reciprocal_offer": return 1 / a["bid"]
    if kind == "sell_base": return a["base"] * a["bid"]
    if kind == "buy_base": return a["price"] / a["offer"]
    if kind == "round_trip": return a["base"] - a["base"] * a["bid"] / a["offer"]
    if kind == "offer_from_recip_bid": return 1 / a["recip_bid"]
    if kind == "bid_from_recip_offer": return 1 / a["recip_offer"]
    if kind == "dealer_markup": return (a["client_offer"] - a["interbank_offer"]) * a["base"]
    if kind == "reciprocal_spread_pips": return (1/a["recip_bid"] - 1/a["recip_offer"]) * a["scale"]
    if kind == "markup_from_recip_bid": return (1/a["recip_bid"] - a["interbank_offer"]) * a["base"]

    if kind == "cross_multiply_bid": return a["x_bid"] * a["y_bid"]
    if kind == "cross_multiply_offer": return a["x_offer"] * a["y_offer"]
    if kind == "cross_divide_bid": return a["num_bid"] / a["den_offer"]
    if kind == "cross_divide_offer": return a["num_offer"] / a["den_bid"]
    if kind == "triangle_profit":
        amount = a["start"]
        for op, rate in a["legs"]:
            amount = amount * rate if op == "mul" else amount / rate
        return amount - a["start"]
    if kind == "triangle_return": return calc("triangle_profit", a) / a["start"] * 100
    if kind == "implied_cross_gap": return (a["dealer"] - a["leg1"] * a["leg2"]) * a["scale"]
    if kind == "max_noarb_cross": return a["leg1_offer"] * a["leg2_offer"]

    if kind == "cirp_forward": return a["spot"] * (1 + a["ip"] * a["t"]) / (1 + a["ib"] * a["t"])
    if kind == "cirp_forward_compound": return a["spot"] * (1 + a["ip"]) ** a["years"] / (1 + a["ib"]) ** a["years"]
    if kind == "cirp_price_rate": return ((a["forward"] / a["spot"]) * (1 + a["ib"] * a["t"]) - 1) / a["t"] * 100
    if kind == "cirp_base_rate": return ((1 + a["ip"] * a["t"]) * a["spot"] / a["forward"] - 1) / a["t"] * 100
    if kind == "forward_premium": return (a["forward"] / a["spot"] - 1) / a["t"] * 100
    if kind == "cash_carry_profit":
        base_at_maturity = a["price_borrow"] / a["spot"] * (1 + a["ib"] * a["t"])
        locked_price = base_at_maturity * a["market_forward"]
        repayment = a["price_borrow"] * (1 + a["ip"] * a["t"])
        return locked_price - repayment
    if kind == "reverse_carry_profit":
        price_at_maturity = a["base_borrow"] * a["spot"] * (1 + a["ip"] * a["t"])
        base_bought = price_at_maturity / a["market_forward"]
        repayment = a["base_borrow"] * (1 + a["ib"] * a["t"])
        return base_bought - repayment

    if kind == "forward_points": return (a["forward"] - a["spot"]) * a["scale"]
    if kind == "outright_from_points": return a["spot"] + a["points"] / a["scale"]
    if kind == "interpolate_points": return a["near"] + (a["days"] - a["near_days"]) / (a["far_days"] - a["near_days"]) * (a["far"] - a["near"])
    if kind == "broken_outright": return a["spot"] + calc("interpolate_points", a) / a["scale"]
    if kind == "days_from_points": return a["near_days"] + (a["points"] - a["near"]) / (a["far"] - a["near"]) * (a["far_days"] - a["near_days"])
    if kind == "far_points_from_broken":
        broken = (a["outright"] - a["spot"]) * a["scale"]
        weight = (a["days"] - a["near_days"]) / (a["far_days"] - a["near_days"])
        return a["near"] + (broken - a["near"]) / weight
    if kind == "annualized_points_premium": return a["points"] / a["scale"] / a["spot"] * a["basis"] / a["days"] * 100

    if kind == "mtm_long": return a["notional"] * (a["offset"] - a["original"]) / (1 + a["discount_rate"] * a["t"])
    if kind == "mtm_short": return a["notional"] * (a["original"] - a["offset"]) / (1 + a["discount_rate"] * a["t"])
    if kind == "mtm_long_allin":
        offset = a["spot_bid"] + a["points_bid"] / a["scale"]
        return a["notional"] * (offset - a["original"]) / (1 + a["discount_rate"] * a["t"])
    if kind == "mtm_short_allin":
        offset = a["spot_offer"] + a["points_offer"] / a["scale"]
        return a["notional"] * (a["original"] - offset) / (1 + a["discount_rate"] * a["t"])
    if kind == "mtm_price_notional_long":
        original_base = a["price_notional"] / a["original"]
        return original_base * (a["offset"] - a["original"]) / (1 + a["discount_rate"] * a["t"])
    if kind == "offset_from_mtm": return a["original"] + a["value"] * (1 + a["discount_rate"] * a["t"]) / a["notional"]

    if kind == "uip_change": return (a["ip"] - a["ib"]) * 100
    if kind == "uip_expected_spot_exact": return a["spot"] * (1 + a["ip"] * a["t"]) / (1 + a["ib"] * a["t"])
    if kind == "unhedged_base_return": return ((1 + a["ib"] * a["t"]) * a["future_spot"] / a["spot"] - 1) * 100
    if kind == "unhedged_price_return": return ((1 + a["ip"] * a["t"]) * a["spot"] / a["future_spot"] - 1) * 100
    if kind == "forecast_error": return (a["forecast"] - a["actual"]) / a["actual"] * 100
    if kind == "weighted_forecast": return sum(w * f for w, f in zip(a["weights"], a["forecasts"]))
    if kind == "forecast_abs_error_difference": return abs(a["spot_forecast"]-a["actual"])-abs(a["forward_forecast"]-a["actual"])
    if kind == "expected_spot_from_change": return a["spot"] * (1 + a["change"])
    if kind == "rate_from_expected_spot": return ((a["expected_spot"] / a["spot"]) * (1 + a["ib"] * a["t"]) - 1) / a["t"] * 100

    if kind == "absolute_ppp": return a["price_foreign"] / a["price_domestic"]
    if kind == "relative_ppp_exact": return a["spot"] * (1 + a["infl_foreign"]) ** a["years"] / (1 + a["infl_domestic"]) ** a["years"]
    if kind == "relative_ppp_approx_change": return (a["infl_foreign"] - a["infl_domestic"]) * a["years"] * 100
    if kind == "ppp_overvaluation": return (a["actual"] / a["fair"] - 1) * 100
    if kind == "foreign_inflation_from_spot": return (((a["future"] / a["spot"]) ** (1 / a["years"]) * (1 + a["infl_domestic"])) - 1) * 100
    if kind == "domestic_price_level": return a["price_foreign"] / a["spot"]
    if kind == "real_exchange_index": return a["nominal_index"] * a["domestic_price_index"] / a["foreign_price_index"]
    if kind == "law_one_price_gap": return a["foreign_market_price"] - a["spot"] * a["domestic_price"]

    if kind == "fisher_real": return (a["nominal"] - a["inflation"]) * 100
    if kind == "exact_real": return ((1 + a["nominal"]) / (1 + a["inflation"]) - 1) * 100
    if kind == "nominal_from_fisher": return (a["real"] + a["inflation"]) * 100
    if kind == "real_differential": return ((a["nominal_foreign"] - a["nominal_domestic"]) - (a["infl_foreign"] - a["infl_domestic"])) * 100
    if kind == "parity_gap": return ((a["forward"] / a["spot"] - 1) - (a["ip"] - a["ib"]) * a["t"]) * 10000
    if kind == "linked_forward": return a["spot"] * (1 + a["infl_foreign"]) ** a["years"] / (1 + a["infl_domestic"]) ** a["years"]
    if kind == "implied_inflation_diff": return (a["forward"] / a["spot"] - 1) / a["t"] * 100

    if kind == "carry_profit": return a["borrow"] * a["spot"] * (1 + a["target_rate"] * a["t"]) / a["future_spot"] - a["borrow"] * (1 + a["funding_rate"] * a["t"])
    if kind == "carry_return": return calc("carry_profit", a) / a["borrow"] * 100
    if kind == "carry_breakeven_spot": return a["spot"] * (1 + a["target_rate"] * a["t"]) / (1 + a["funding_rate"] * a["t"])
    if kind == "carry_target_rate": return ((a["ending_funding"] * a["future_spot"] / (a["borrow"] * a["spot"])) - 1) / a["t"] * 100
    if kind == "carry_max_depreciation": return (calc("carry_breakeven_spot", a) / a["spot"] - 1) * 100
    if kind == "carry_required_spot": return a["borrow"] * a["spot"] * (1 + a["target_rate"] * a["t"]) / (a["borrow"] * (1 + a["funding_rate"] * a["t"]) + a["desired_profit"])

    if kind == "bop_offset": return -a["balance"]
    if kind == "reserve_months": return a["reserves"] / a["annual_imports"] * 12
    if kind == "m2_reserves": return a["m2"] / a["reserves"]
    if kind == "terms_trade": return a["export_index"] / a["import_index"] * 100
    if kind == "pass_through": return a["depreciation"] * a["coefficient"]
    if kind == "monetary_depreciation": return a["money_growth"] - a["foreign_money_growth"]
    if kind == "debt_gdp": return a["debt"] / a["gdp"] * 100
    if kind == "current_account_gdp": return a["current_account"] / a["gdp"] * 100
    if kind == "reserve_change": return (a["ending"] / a["beginning"] - 1) * 100
    if kind == "weighted_currency_change": return sum(w * r for w, r in zip(a["weights"], a["changes"])) * 100
    if kind == "m2_reserve_ratio_increase": return a["ending_m2"]/a["ending_reserves"] - a["beginning_m2"]/a["beginning_reserves"]
    raise KeyError(kind)


questions: list[dict[str, Any]] = []


def add(code: str, block: int, difficulty: str, title: str, stem: str, kind: str,
        inputs: dict[str, Any], decimals: int, unit: str, *, edge: bool = False,
        exhibit: dict[str, Any] | None = None, layout: str = "half") -> None:
    value = calc(kind, inputs)
    questions.append({
        "code": code, "module": BLOCKS[block], "title": title, "difficulty": difficulty,
        "coverage_ids": [code], "source_ref": REFS[block], "stem": stem, "exhibit": exhibit,
        "rounding": f"Round to {decimals} decimal place{'s' if decimals != 1 else ''}.",
        "answer": {"value": value, "decimals": decimals, "unit": unit},
        "verification": {"computed": value, "method": f"Builder calculation: {kind}"},
        "layout": layout, "working_lines": 22 if layout == "full" else 10,
        "audit": {"formula": kind, "inputs": inputs, "edge": edge},
    })


E, C, V = DIFFICULTIES

# 1. Spot quote mechanics: quote direction, side selection, reciprocals, and spreads.
add("spot-spread-pips-eur", 0, E, "Bid-offer spread in pips", "A dealer quotes USD/EUR at 1.0842-1.0847 (USD per EUR). Calculate the bid-offer spread in pips; one pip is 0.0001.", "spread_pips", {"bid": 1.0842, "offer": 1.0847, "scale": 10000}, 1, "pips")
add("spot-sell-base", 0, E, "Selling the base currency", "A dealer quotes CAD/GBP at 1.7210-1.7224. A client sells GBP 85,000 to the dealer. Calculate the CAD proceeds.", "sell_base", {"base": 85000, "bid": 1.7210}, 2, "CAD")
add("spot-buy-base", 0, E, "Buying the base currency", "A dealer quotes CHF/USD at 0.8790-0.8796. A client spends CHF 140,000 to buy US dollars. Calculate the USD purchased.", "buy_base", {"price": 140000, "offer": .8796}, 2, "USD")
add("spot-reciprocal-bid", 0, C, "Reciprocal quote bid", "The market quote JPY/AUD is 97.20-97.34. Calculate the bid on the reciprocal AUD/JPY quote.", "reciprocal_bid", {"offer": 97.34}, 6, "AUD per JPY")
add("spot-reciprocal-offer", 0, C, "Reciprocal quote offer", "The market quote NOK/EUR is 11.4260-11.4380. Calculate the offer on the reciprocal EUR/NOK quote.", "reciprocal_offer", {"bid": 11.4260}, 6, "EUR per NOK")
add("spot-percent-spread", 0, C, "Percentage bid-offer spread", "A currency is quoted at 6.7820-6.7900 in price-currency units per base-currency unit. Using the arithmetic midpoint, calculate the spread as a percentage of the midpoint.", "spread_pct", {"bid": 6.7820, "offer": 6.7900, "mid": (6.7820+6.7900)/2}, 4, "%")
add("spot-jpy-pips", 0, C, "JPY quote spread", "A dealer quotes JPY/USD at 149.18-149.27. Calculate the bid-offer spread in pips; for this JPY quote, one pip is 0.01.", "spread_pips", {"bid": 149.18, "offer": 149.27, "scale": 100}, 1, "pips", edge=True)
add("spot-roundtrip-loss", 0, C, "Immediate round-trip cost", "A client starts with EUR 250,000. The dealer quotes USD/EUR at 1.0915-1.0923. The client sells all euros at the bid and immediately buys euros back at the offer. Calculate the loss in euros.", "round_trip", {"base": 250000, "bid": 1.0915, "offer": 1.0923}, 2, "EUR")
add("spot-reconstruct-offer", 0, V, "Reconstruct an original two-way spread", "The reciprocal GBP/NZD quote is 0.486900-0.487614. Invert both executable sides to obtain the original NZD/GBP quote, then calculate its bid-offer spread in pips using a 10,000-point scale. Report only the spread.", "reciprocal_spread_pips", {"recip_bid":.486900,"recip_offer":.487614,"scale":10000}, 2, "pips", edge=True, layout="full")
add("spot-dealer-markup", 0, V, "Markup from a reciprocal client quote", "The interbank USD/EUR offer is 1.0764. A dealer quotes a client a bid of 0.928160 on the reciprocal EUR/USD pair. The client uses USD to buy EUR 3,750,000, so the reciprocal bid determines the client's USD/EUR offer. Calculate the dealer's incremental USD receipts relative to the interbank offer.", "markup_from_recip_bid", {"recip_bid":.928160,"interbank_offer":1.0764,"base":3750000}, 2, "USD", edge=True, layout="full")

# 2. Cross rates and triangular arbitrage.
add("cross-multiply-bid", 1, E, "Cross-rate bid by multiplication", "The USD/EUR bid is 1.0820 and the JPY/USD bid is 148.40. Calculate the implied JPY/EUR bid.", "cross_multiply_bid", {"x_bid": 1.0820, "y_bid": 148.40}, 4, "JPY per EUR")
add("cross-multiply-offer", 1, E, "Cross-rate offer by multiplication", "The CHF/GBP offer is 1.1190 and the SEK/CHF offer is 11.8050. Calculate the implied SEK/GBP offer.", "cross_multiply_offer", {"x_offer": 1.1190, "y_offer": 11.8050}, 4, "SEK per GBP")
add("cross-divide-bid", 1, E, "Cross-rate bid by division", "The USD/AUD bid is 0.6580. The USD/NZD offer is 0.6125. Calculate the implied NZD/AUD bid.", "cross_divide_bid", {"num_bid": .6580, "den_offer": .6125}, 6, "NZD per AUD")
add("cross-divide-offer", 1, C, "Cross-rate offer with correct sides", "The EUR/CAD offer is 0.6848 and the EUR/CHF bid is 1.0385. Calculate the implied CHF/CAD offer.", "cross_divide_offer", {"num_offer": .6848, "den_bid": 1.0385}, 6, "CHF per CAD")
add("triangle-profit-usd", 1, C, "Three-leg arbitrage profit", "Start with USD 1,000,000. Execute this fixed route using executable quotes: buy EUR at 1.0800 USD/EUR, sell EUR for GBP at 0.8620 GBP/EUR, and sell GBP for USD at 1.2550 USD/GBP. Calculate the terminal profit in USD.", "triangle_profit", {"start": 1000000, "legs": [["div",1.0800],["mul",.8620],["mul",1.2550]]}, 2, "USD")
add("triangle-return-eur", 1, C, "Triangular arbitrage return", "Start with EUR 500,000. Sell EUR for CHF at 0.9540 CHF/EUR, sell CHF for USD at 1.1180 USD/CHF, and buy EUR at 1.0640 USD/EUR. Calculate the route's percentage return on starting euros.", "triangle_return", {"start": 500000, "legs": [["mul",.9540],["mul",1.1180],["div",1.0640]]}, 4, "%")
add("cross-gap-pips", 1, C, "Dealer cross-rate gap", "The executable USD/EUR bid is 1.0740 and the executable CAD/USD bid is 1.3610, implying a synthetic CAD/EUR bid. A dealer's direct CAD/EUR bid is 1.4635. Calculate direct bid minus synthetic bid in pips, where one pip is 0.0001.", "implied_cross_gap", {"dealer": 1.4635, "leg1": 1.0740, "leg2": 1.3610, "scale": 10000}, 1, "pips")
add("max-noarb-cross-offer", 1, C, "Synthetic cross-rate offer", "The USD/GBP offer is 1.2690 and the NOK/USD offer is 10.5820. Calculate the executable synthetic NOK/GBP offer obtained through USD.", "max_noarb_cross", {"leg1_offer": 1.2690, "leg2_offer": 10.5820}, 5, "NOK per GBP")
add("triangle-reverse-route", 1, V, "Reverse triangular route", "Start with JPY 120,000,000. Buy USD at 149.30 JPY/USD, buy CHF at 1.1090 USD/CHF, and sell CHF for JPY at 165.70 JPY/CHF. Calculate the terminal profit in JPY.", "triangle_profit", {"start": 120000000, "legs": [["div",149.30],["div",1.1090],["mul",165.70]]}, 0, "JPY", layout="full")
add("triangle-four-step-return", 1, V, "Cross-market arbitrage return", "Start with GBP 2,000,000. Sell GBP for EUR at 1.1660 EUR/GBP, sell EUR for CHF at 0.9485 CHF/EUR, sell CHF for USD at 1.1210 USD/CHF, and buy GBP at 1.2380 USD/GBP. Calculate the percentage return on starting GBP.", "triangle_return", {"start": 2000000, "legs": [["mul",1.1660],["mul",.9485],["mul",1.1210],["div",1.2380]]}, 4, "%", layout="full")

# 3. Covered interest parity.
add("cirp-basic-forward", 2, E, "CIRP forward rate", "The spot USD/EUR rate is 1.0900. The 90-day USD and EUR money-market rates are 4.80% and 3.20%, respectively, on a 360-day simple-interest basis. Calculate the no-arbitrage 90-day USD/EUR forward rate.", "cirp_forward", {"spot":1.09,"ip":.048,"ib":.032,"t":.25}, 6, "USD per EUR")
add("cirp-forward-premium", 2, E, "Annualized forward premium", "The spot CAD/USD rate is 1.3500 and the 180-day forward rate is 1.3635. Calculate the annualized forward premium on USD using simple annualization and a 360-day year.", "forward_premium", {"spot":1.35,"forward":1.3635,"t":.5}, 3, "%")
add("cirp-price-rate", 2, E, "Implied price-currency rate", "The spot CHF/GBP rate is 1.1100 and the one-year forward rate is 1.1265. The GBP interest rate is 3.00%. Under covered interest parity, calculate the CHF interest rate.", "cirp_price_rate", {"spot":1.11,"forward":1.1265,"ib":.03,"t":1}, 3, "%")
add("cirp-base-rate", 2, C, "Implied base-currency rate", "The spot NOK/EUR rate is 11.4200 and the nine-month forward rate is 11.5400. The nine-month NOK annualized money-market rate is 4.60% on a simple basis. Under covered interest parity, calculate the annualized EUR rate.", "cirp_base_rate", {"spot":11.42,"forward":11.54,"ip":.046,"t":.75}, 3, "%")
add("cirp-45-day", 2, C, "Short-dated CIRP", "The spot USD/CHF rate is 1.1320. Annualized USD and CHF simple rates are 5.10% and 1.70%. Using a 360-day year, calculate the 45-day USD/CHF no-arbitrage forward rate.", "cirp_forward", {"spot":1.132,"ip":.051,"ib":.017,"t":45/360}, 6, "USD per CHF")
add("cirp-365-basis", 2, C, "CIRP on a 365-day basis", "The spot NZD/AUD rate is 1.0740. Annualized NZD and AUD simple rates are 5.70% and 4.35%. Calculate the 120-day forward rate using an Actual/365 year fraction.", "cirp_forward", {"spot":1.074,"ip":.057,"ib":.0435,"t":120/365}, 6, "NZD per AUD", edge=True)
add("cash-carry-profit", 2, C, "Cash-and-carry arbitrage", "The spot USD/EUR rate is 1.0800. Six-month annualized simple rates are 5.00% in USD and 3.00% in EUR. The market six-month forward is 1.1000 USD/EUR. Borrow USD 2,000,000, convert to EUR, invest, and sell the EUR proceeds forward. Calculate the locked profit in USD after repaying the USD loan; use a 0.5-year fraction.", "cash_carry_profit", {"price_borrow":2000000,"spot":1.08,"ib":.03,"ip":.05,"t":.5,"market_forward":1.10}, 2, "USD")
add("reverse-carry-profit", 2, C, "Reverse cash-and-carry arbitrage", "The spot CAD/GBP rate is 1.7100. Three-month annualized simple rates are 4.40% in CAD and 5.20% in GBP. The market three-month forward is 1.6900 CAD/GBP. Borrow GBP 1,000,000, convert to CAD, invest, and use the forward to repurchase GBP. Calculate the locked profit in GBP after loan repayment; use a 0.25-year fraction.", "reverse_carry_profit", {"base_borrow":1000000,"spot":1.71,"ip":.044,"ib":.052,"t":.25,"market_forward":1.69}, 2, "GBP")
add("cirp-reverse-spot", 2, V, "Recover spot from the forward", "A 210-day SEK/EUR forward is 11.3650. Annualized simple SEK and EUR rates are 4.10% and 2.80%, using a 360-day basis. Under covered interest parity, calculate the current spot SEK/EUR rate.", "cirp_forward", {"spot":11.3650*(1+.028*210/360)/(1+.041*210/360),"ip":.041,"ib":.028,"t":210/360}, 6, "SEK per EUR", edge=True, layout="full")
questions[-1]["answer"]["value"] = questions[-1]["audit"]["inputs"]["spot"]
questions[-1]["verification"]["computed"] = questions[-1]["audit"]["inputs"]["spot"]
questions[-1]["audit"]["formula"] = "stored_spot_reverse_cirp"
questions[-1]["audit"]["inputs"]["forward"] = 11.3650
add("cirp-arb-profit-large", 2, V, "Covered arbitrage with a nonstandard tenor", "The spot PLN/USD rate is 4.0200. The 150-day annualized simple PLN and USD rates are 6.20% and 4.40% on a 360-day basis. A bank quotes a 150-day forward of 4.0750 PLN/USD. Borrow PLN 8,000,000, buy and invest USD, then sell the USD proceeds forward. Calculate the locked PLN profit after repaying the PLN loan.", "cash_carry_profit", {"price_borrow":8000000,"spot":4.02,"ib":.044,"ip":.062,"t":150/360,"market_forward":4.075}, 2, "PLN", layout="full")

# 4. Forward points and broken dates.
add("points-basic", 3, E, "Forward points", "The spot USD/EUR rate is 1.0875 and the three-month forward rate is 1.0928. Calculate the forward points, using a 10,000-point scale.", "forward_points", {"forward":1.0928,"spot":1.0875,"scale":10000}, 1, "points")
add("outright-from-points", 3, E, "Outright forward from points", "The spot CHF/USD rate is 0.8840 and the six-month forward points are -72 on a 10,000-point scale. Calculate the outright forward rate.", "outright_from_points", {"spot":.8840,"points":-72,"scale":10000}, 6, "CHF per USD")
add("jpy-points", 3, E, "JPY forward points", "The spot JPY/AUD rate is 98.40 and the forward rate is 97.85. Calculate the forward points using the JPY convention of 100 points per unit.", "forward_points", {"forward":97.85,"spot":98.40,"scale":100}, 1, "points", edge=True)
add("interpolate-points-75", 3, C, "Broken-date point interpolation", "The 60-day and 90-day forward points are 42 and 69. Using linear interpolation of points, calculate the 75-day forward points.", "interpolate_points", {"near":42,"far":69,"near_days":60,"far_days":90,"days":75}, 2, "points")
add("broken-outright", 3, C, "Broken-date outright forward", "The spot USD/GBP rate is 1.2670. Its 30-day and 60-day forward points are 18 and 45 on a 10,000-point scale. Using linear interpolation, calculate the 47-day outright forward rate.", "broken_outright", {"spot":1.267,"near":18,"far":45,"near_days":30,"far_days":60,"days":47,"scale":10000}, 6, "USD per GBP")
add("negative-point-interpolation", 3, C, "Interpolate negative points", "The 90-day and 180-day CAD/USD forward points are -35 and -92. Using linear interpolation, calculate the 135-day forward points.", "interpolate_points", {"near":-35,"far":-92,"near_days":90,"far_days":180,"days":135}, 2, "points", edge=True)
add("annualized-point-premium", 3, C, "Annualized premium from points", "The spot NOK/EUR rate is 11.3000 and its 72-day forward points are 146 on a 10,000-point scale. Using a 360-day year and simple annualization, calculate the annualized forward premium on EUR.", "annualized_points_premium", {"spot":11.3,"points":146,"scale":10000,"basis":360,"days":72}, 3, "%")
add("recover-broken-days", 3, C, "Recover a broken-date tenor", "The 30-day and 90-day forward points are 12 and 54. A broken-date contract has 33 forward points. Assuming linear interpolation, calculate its tenor in days.", "days_from_points", {"near":12,"far":54,"near_days":30,"far_days":90,"points":33}, 1, "days")
add("two-stage-broken-outright", 3, V, "Broken-date outright with JPY scaling", "The spot JPY/EUR rate is 161.25. The 120-day and 180-day forward points are -48 and -81 on a 100-point-per-unit JPY scale. Using linear interpolation, calculate the 157-day outright forward rate.", "broken_outright", {"spot":161.25,"near":-48,"far":-81,"near_days":120,"far_days":180,"days":157,"scale":100}, 4, "JPY per EUR", edge=True, layout="full")
add("reverse-interpolation-dense", 3, V, "Reverse broken-date interpolation", "A 64-day USD/CHF forward is 1.127260 and spot is 1.126000. The 30-day forward points are 4 on a 10,000-point scale. Assuming linear interpolation between 30 and 90 days, calculate the 90-day forward points.", "far_points_from_broken", {"outright":1.127260,"spot":1.126000,"scale":10000,"near":4,"near_days":30,"far_days":90,"days":64}, 2, "points", layout="full")

# 5. Mark-to-market of forward contracts.
add("mtm-long-basic", 4, E, "Value of a long base-currency forward", "A long EUR forward has EUR 500,000 notional and an original rate of 1.0800 USD/EUR. An offsetting forward sale is now available at 1.0950. Settlement is immediate. Calculate the contract value in USD.", "mtm_long", {"notional":500000,"offset":1.095,"original":1.08,"discount_rate":0,"t":0}, 2, "USD")
add("mtm-short-basic", 4, E, "Value of a short base-currency forward", "A short GBP forward has GBP 300,000 notional and an original rate of 1.2600 USD/GBP. An offsetting purchase is now available at 1.2450. Settlement is immediate. Calculate the contract value in USD.", "mtm_short", {"notional":300000,"offset":1.245,"original":1.26,"discount_rate":0,"t":0}, 2, "USD")
add("mtm-long-discounted", 4, E, "Discounted forward value", "A long AUD forward has AUD 800,000 notional, an original rate of 0.6500 USD/AUD, and a current offsetting sale rate of 0.6580. Settlement is in 90 days. Discount the USD cash flow at 4.00% simple annual interest using a 360-day year. Calculate today's USD value.", "mtm_long", {"notional":800000,"offset":.658,"original":.65,"discount_rate":.04,"t":.25}, 2, "USD")
add("mtm-long-allin", 4, C, "Offset rate from spot and points", "A long EUR forward has EUR 1,200,000 notional and an original rate of 1.0880 USD/EUR. With 60 days remaining, the spot bid is 1.0970 and the 60-day bid forward points are 24 on a 10,000-point scale. Discount at a 4.50% simple USD rate on a 360-day basis. Calculate the position's USD value.", "mtm_long_allin", {"notional":1200000,"original":1.088,"spot_bid":1.097,"points_bid":24,"scale":10000,"discount_rate":.045,"t":60/360}, 2, "USD")
add("mtm-short-allin", 4, C, "Short forward using the offer side", "A short CAD forward has CAD 2,000,000 notional and an original rate of 0.7420 USD/CAD. With 45 days remaining, spot offer is 0.7350 and offer forward points are -8 on a 10,000-point scale. Discount at a 5.00% simple USD rate using 360 days. Calculate the position's USD value.", "mtm_short_allin", {"notional":2000000,"original":.742,"spot_offer":.735,"points_offer":-8,"scale":10000,"discount_rate":.05,"t":45/360}, 2, "USD", edge=True)
add("mtm-negative-long", 4, C, "Negative long-forward value", "A long NZD forward has NZD 900,000 notional and an original rate of 0.6200 USD/NZD. The current 120-day offsetting sale rate is 0.6060. Discount at 4.80% simple USD interest on a 360-day basis. Calculate today's USD value, retaining the sign.", "mtm_long", {"notional":900000,"offset":.606,"original":.62,"discount_rate":.048,"t":120/360}, 2, "USD", edge=True)
add("mtm-price-notional", 4, C, "Position stated in price currency", "A long EUR forward was specified as paying USD 1,100,000 at an original rate of 1.1000 USD/EUR. The current offsetting EUR sale rate is 1.1250, with 180 days remaining. Discount at 4.00% simple USD interest using a 360-day year. Calculate today's USD value.", "mtm_price_notional_long", {"price_notional":1100000,"original":1.10,"offset":1.125,"discount_rate":.04,"t":.5}, 2, "USD", edge=True)
add("mtm-recover-offset", 4, C, "Recover the offsetting rate", "A long CHF forward has CHF 750,000 notional and an original rate of 1.1050 USD/CHF. Its current value is USD 10,927.15 with 90 days remaining. The USD simple discount rate is 4.00% on a 360-day basis. Calculate the offsetting forward rate.", "offset_from_mtm", {"original":1.105,"value":10927.15,"discount_rate":.04,"t":.25,"notional":750000}, 6, "USD per CHF")
add("mtm-broken-date-long", 4, V, "Broken-date mark-to-market", "A long GBP forward has GBP 2,500,000 notional and an original rate of 1.2550 USD/GBP. There are 73 days to settlement. Spot bid is 1.2700; 60-day and 90-day bid forward points are 20 and 41 on a 10,000-point scale. Linearly interpolate the points and discount the resulting USD cash flow at 5.20% simple interest on a 360-day basis. Calculate today's USD value.", "mtm_long_allin", {"notional":2500000,"original":1.255,"spot_bid":1.27,"points_bid":20+(73-60)/(90-60)*(41-20),"scale":10000,"discount_rate":.052,"t":73/360}, 2, "USD", layout="full")
add("mtm-broken-date-short", 4, V, "Broken-date short-forward valuation", "A short EUR forward has EUR 1,800,000 notional and an original rate of 1.0750 USD/EUR. There are 110 days remaining. Spot offer is 1.0610; 90-day and 180-day offer points are 36 and 95 on a 10,000-point scale. Interpolate the points linearly and discount the USD cash flow at 4.70% simple interest on a 360-day basis. Calculate today's signed USD value.", "mtm_short_allin", {"notional":1800000,"original":1.075,"spot_offer":1.061,"points_offer":36+(110-90)/(180-90)*(95-36),"scale":10000,"discount_rate":.047,"t":110/360}, 2, "USD", layout="full")

# 6. UIP and exchange-rate forecasts.
add("uip-change-basic", 5, E, "UIP expected currency change", "The one-year interest rates are 5.20% in the price-currency country and 3.10% in the base-currency country. Under the approximate UIP relation for a price/base quote, calculate the expected percentage change in the spot rate.", "uip_change", {"ip":.052,"ib":.031}, 2, "%")
add("uip-exact-spot", 5, E, "UIP expected spot", "The spot USD/EUR rate is 1.0800. One-year USD and EUR interest rates are 4.50% and 3.00%. Using the exact UIP relation, calculate the expected one-year USD/EUR spot rate.", "uip_expected_spot_exact", {"spot":1.08,"ip":.045,"ib":.03,"t":1}, 6, "USD per EUR")
add("forecast-from-change", 5, E, "Spot forecast from an expected change", "The current CAD/USD rate is 1.3500. An analyst expects USD to appreciate 2.40% against CAD, expressed as an increase in CAD/USD. Calculate the forecast spot rate.", "expected_spot_from_change", {"spot":1.35,"change":.024}, 6, "CAD per USD")
add("unhedged-base-return", 5, C, "Unhedged foreign investment return", "A USD investor buys EUR at a spot rate of 1.1000 USD/EUR, earns 3.50% in euros for one year, and converts back when spot is 1.0600 USD/EUR. Calculate the investor's USD return.", "unhedged_base_return", {"ib":.035,"ip":0,"spot":1.10,"future_spot":1.06,"t":1}, 3, "%")
add("unhedged-price-return", 5, C, "Return to a base-currency investor", "A EUR investor converts into USD when USD/EUR is 1.0900, earns 5.00% in USD for one year, and converts back when USD/EUR is 1.1250. Calculate the EUR return.", "unhedged_price_return", {"ip":.05,"spot":1.09,"future_spot":1.125,"t":1}, 3, "%")
add("uip-rate-from-forecast", 5, C, "Interest rate implied by UIP", "The spot SEK/EUR rate is 11.3000 and its exact expected one-year spot under UIP is 11.5200. The EUR interest rate is 2.50%. Calculate the SEK interest rate implied by UIP.", "rate_from_expected_spot", {"expected_spot":11.52,"spot":11.3,"ib":.025,"t":1}, 3, "%")
add("forecast-error", 5, C, "Percentage forecast error", "An exchange-rate model forecast 0.9250 CHF/USD for year-end; the realized rate was 0.9010. Calculate the forecast error as (forecast minus actual) divided by actual.", "forecast_error", {"forecast":.925,"actual":.901}, 3, "%")
add("spot-versus-forward-forecast", 5, C, "Current-spot versus forward forecast", "At the forecast date, spot USD/EUR is 1.0750 and the one-year forward is 1.0900. The realized one-year spot is 1.1000. Treat current spot and the forward as two competing forecasts. Calculate the current-spot forecast's absolute error minus the forward forecast's absolute error.", "forecast_abs_error_difference", {"spot_forecast":1.075,"forward_forecast":1.09,"actual":1.10}, 6, "USD per EUR")
add("uip-multiyear-exact", 5, V, "Linked two-year UIP forecast", "The current NZD/AUD rate is 1.0700. For each of the next two years, NZD and AUD interest rates are expected to remain 5.60% and 4.10%. Assuming exact UIP holds each year, calculate the expected spot rate in two years.", "uip_expected_spot_exact", {"spot":1.07,"ip":(1+.056)**2-1,"ib":(1+.041)**2-1,"t":1}, 6, "NZD per AUD", layout="full")
add("uip-return-gap", 5, V, "Return after an exchange-rate surprise", "A GBP investor can earn 4.20% in GBP or convert at 1.2600 USD/GBP, earn 5.10% in USD, and convert back one year later at 1.3000 USD/GBP. Calculate the USD strategy's GBP return minus the domestic GBP return, in basis points.", "unhedged_price_return", {"ip":.051,"spot":1.26,"future_spot":1.30,"t":1}, 3, "%", layout="full")
questions[-1]["answer"]["value"] = (questions[-1]["answer"]["value"] - 4.2) * 100
questions[-1]["verification"]["computed"] = questions[-1]["answer"]["value"]
questions[-1]["answer"]["unit"] = "bp"
questions[-1]["answer"]["decimals"] = 1
questions[-1]["rounding"] = "Round to 1 decimal place."
questions[-1]["audit"]["formula"] = "unhedged_price_return_gap"
questions[-1]["audit"]["inputs"]["domestic_return"] = .042

# 7. PPP and fair value.
add("absolute-ppp", 6, E, "Absolute PPP exchange rate", "An identical consumption basket costs FC 5,400 abroad and DC 450 domestically. For a quote in foreign currency per domestic currency, calculate the absolute-PPP exchange rate.", "absolute_ppp", {"price_foreign":5400,"price_domestic":450}, 4, "FC per DC")
add("relative-ppp-approx", 6, E, "Approximate relative PPP change", "Annual inflation is expected to be 5.50% in the foreign country and 2.00% in the domestic country for one year. Using approximate relative PPP for a foreign/domestic quote, calculate the expected percentage change in spot.", "relative_ppp_approx_change", {"infl_foreign":.055,"infl_domestic":.02,"years":1}, 2, "%")
add("relative-ppp-exact", 6, E, "Exact relative PPP forecast", "The current PLN/EUR spot rate is 4.3000. Expected one-year inflation is 4.00% in Poland and 2.00% in the euro area. Using exact relative PPP, calculate the one-year fair-value spot rate.", "relative_ppp_exact", {"spot":4.3,"infl_foreign":.04,"infl_domestic":.02,"years":1}, 6, "PLN per EUR")
add("ppp-overvaluation", 6, C, "Currency overvaluation", "A PPP model estimates fair value at 7.2500 price-currency units per base-currency unit, while spot is 7.6850. Calculate spot's percentage overvaluation relative to PPP fair value.", "ppp_overvaluation", {"actual":7.685,"fair":7.25}, 3, "%")
add("ppp-two-year", 6, C, "Multi-year relative PPP", "The spot MXN/USD rate is 17.2000. Annual inflation over the next three years is expected to be 4.50% in Mexico and 2.20% in the United States. Using exact relative PPP with constant annual rates, calculate the three-year fair-value spot rate.", "relative_ppp_exact", {"spot":17.2,"infl_foreign":.045,"infl_domestic":.022,"years":3}, 5, "MXN per USD")
add("ppp-recover-inflation", 6, C, "Recover expected inflation", "The current CZK/EUR rate is 24.5000 and its two-year relative-PPP fair value is 25.2300. Euro-area inflation is expected to be 2.00% annually. Assuming constant annual rates and exact relative PPP, calculate expected annual Czech inflation.", "foreign_inflation_from_spot", {"future":25.23,"spot":24.5,"years":2,"infl_domestic":.02}, 3, "%")
add("absolute-ppp-domestic-price", 6, C, "Price level implied by absolute PPP", "A standardized basket costs JPY 68,000. The absolute-PPP exchange rate is 162.00 JPY/EUR. Calculate the basket's implied euro-area price.", "domestic_price_level", {"price_foreign":68000,"spot":162}, 2, "EUR")
add("law-one-price-gap", 6, C, "Law-of-one-price gap", "An identical good costs EUR 250 in the euro area. Spot is 1.0800 USD/EUR, while the same good sells for USD 280 in the United States. Calculate the US price minus the exchange-rate-adjusted euro-area price.", "law_one_price_gap", {"foreign_market_price":280,"spot":1.08,"domestic_price":250}, 2, "USD", edge=True)
add("ppp-reverse-base-year", 6, V, "Reverse a PPP path", "The current HUF/EUR rate is 392.00. Over two years, Hungarian inflation is expected at 5.00% annually and euro-area inflation at 2.00% annually. A separate valuation model says the current currency is 6.00% overvalued relative to its current PPP fair value. First recover current PPP fair value, then project it for two years using exact relative PPP. Report the two-year PPP fair-value rate.", "relative_ppp_exact", {"spot":392/1.06,"infl_foreign":.05,"infl_domestic":.02,"years":2}, 4, "HUF per EUR", layout="full")
add("ppp-comparison-gap", 6, V, "PPP forecast comparison", "The current BRL/USD rate is 5.0000. Brazil and US annual inflation are expected at 5.00% and 2.00% for two years. A market strategist forecasts 5.4200. Calculate the strategist forecast minus the exact relative-PPP forecast, in BRL per USD.", "relative_ppp_exact", {"spot":5,"infl_foreign":.05,"infl_domestic":.02,"years":2}, 6, "BRL per USD", layout="full")
questions[-1]["answer"]["value"] = 5.42 - questions[-1]["answer"]["value"]
questions[-1]["verification"]["computed"] = questions[-1]["answer"]["value"]
questions[-1]["audit"]["formula"] = "ppp_forecast_gap"
questions[-1]["audit"]["inputs"]["strategist"] = 5.42

# 8. Fisher relations and linked parity conditions.
add("fisher-real-basic", 7, E, "Approximate real interest rate", "A one-year nominal interest rate is 6.20% and expected inflation is 3.10%. Using the approximate Fisher relation, calculate the real interest rate.", "fisher_real", {"nominal":.062,"inflation":.031}, 2, "%")
add("fisher-nominal", 7, E, "Nominal rate from Fisher relation", "The expected real interest rate is 1.80% and expected inflation is 2.40%. Using the approximate Fisher relation, calculate the nominal interest rate.", "nominal_from_fisher", {"real":.018,"inflation":.024}, 2, "%")
add("exact-real-rate", 7, E, "Exact real interest rate", "A nominal one-year return is 7.00% and inflation over the year is 4.00%. Calculate the exact real return.", "exact_real", {"nominal":.07,"inflation":.04}, 3, "%")
add("real-rate-differential", 7, C, "Real interest-rate differential", "Foreign and domestic nominal rates are 6.00% and 3.50%; expected inflation rates are 4.20% and 2.10%. Using approximate Fisher relations, calculate the foreign real rate minus the domestic real rate.", "real_differential", {"nominal_foreign":.06,"nominal_domestic":.035,"infl_foreign":.042,"infl_domestic":.021}, 2, "%")
add("parity-gap-bp", 7, C, "Covered-parity deviation", "The spot USD/EUR rate is 1.1000 and the one-year forward is 1.1210. USD and EUR rates are 5.00% and 3.20%. Using the approximate relation, calculate the forward premium minus the interest-rate differential, in basis points.", "parity_gap", {"forward":1.121,"spot":1.10,"ip":.05,"ib":.032,"t":1}, 1, "bp")
add("inflation-diff-forward", 7, C, "Inflation differential from forward premium", "The spot CAD/USD rate is 1.3400 and the 180-day forward is 1.3534. If relative PPP and forward-rate parity are linked, calculate the annualized inflation differential implied by the forward premium using simple annualization.", "implied_inflation_diff", {"forward":1.3534,"spot":1.34,"t":.5}, 3, "%")
add("linked-forward-ppp", 7, C, "Forward rate from linked parity", "The spot ZAR/USD rate is 18.5000. Expected annual inflation is 5.20% in South Africa and 2.30% in the United States. If relative PPP and forward-rate parity both hold over two years, calculate the two-year forward rate.", "linked_forward", {"spot":18.5,"infl_foreign":.052,"infl_domestic":.023,"years":2}, 5, "ZAR per USD")
add("exact-vs-approx-real", 7, C, "Exact versus approximate Fisher result", "A nominal rate is 12.00% and expected inflation is 8.00%. Calculate the approximate real rate minus the exact real rate, in basis points.", "exact_real", {"nominal":.12,"inflation":.08}, 3, "%")
questions[-1]["answer"]["value"] = (4.0 - questions[-1]["answer"]["value"]) * 100
questions[-1]["verification"]["computed"] = questions[-1]["answer"]["value"]
questions[-1]["answer"]["unit"] = "bp"; questions[-1]["answer"]["decimals"] = 1; questions[-1]["rounding"] = "Round to 1 decimal place."
questions[-1]["audit"]["formula"] = "fisher_approx_exact_gap"
add("linked-parity-three-year", 7, V, "Three-year linked parity chain", "The spot INR/USD rate is 83.0000. Expected annual inflation is 5.00% in India and 2.00% in the United States for three years. Domestic US nominal rates are expected at 3.50%, and real-rate parity holds. Using approximate Fisher relations to infer the Indian nominal rate, then annual compounding in covered parity over three years, calculate the three-year forward rate.", "cirp_forward_compound", {"spot":83,"ip":.065,"ib":.035,"years":3}, 5, "INR per USD", layout="full")
add("reverse-linked-inflation", 7, V, "Recover inflation from a parity-consistent forward", "The spot TRY/EUR rate is 34.0000 and the two-year forward is 41.0000. Euro-area inflation is expected at 2.00% annually. If exact relative PPP holds over the full two years, calculate the constant annual Turkish inflation rate.", "foreign_inflation_from_spot", {"future":41,"spot":34,"years":2,"infl_domestic":.02}, 3, "%", layout="full")

# 9. Carry trades.
add("carry-profit-basic", 8, E, "Carry-trade profit", "Borrow USD 100,000 at 4.00%, convert at 18.0000 MXN/USD, invest in MXN at 9.00%, and convert back after one year at 18.3000 MXN/USD. Calculate the USD profit after repaying the loan.", "carry_profit", {"borrow":100000,"spot":18,"target_rate":.09,"funding_rate":.04,"t":1,"future_spot":18.3}, 2, "USD")
add("carry-return-basic", 8, E, "Carry-trade return", "Borrow EUR 200,000 at 2.50%, convert at 4.3000 PLN/EUR, invest in PLN at 6.00%, and convert back after one year at 4.3800 PLN/EUR. Calculate profit as a percentage of the borrowed euros.", "carry_return", {"borrow":200000,"spot":4.3,"target_rate":.06,"funding_rate":.025,"t":1,"future_spot":4.38}, 3, "%")
add("carry-breakeven", 8, E, "Carry-trade break-even spot", "A one-year trade funds in USD at 4.50%, converts at 7.2000 CNY/USD, and invests in CNY at 3.00%. Calculate the one-year CNY/USD spot rate at which the trade breaks even.", "carry_breakeven_spot", {"spot":7.2,"target_rate":.03,"funding_rate":.045,"t":1}, 6, "CNY per USD")
add("carry-six-month", 8, C, "Six-month carry profit", "Borrow CHF 500,000 at 1.50% annualized simple interest, convert at 12.0000 NOK/CHF, invest in NOK at 4.50% annualized simple interest, and convert back after 180 days at 12.1000 NOK/CHF. Using a 0.5-year fraction, calculate the CHF profit.", "carry_profit", {"borrow":500000,"spot":12,"target_rate":.045,"funding_rate":.015,"t":.5,"future_spot":12.1}, 2, "CHF")
add("carry-negative", 8, C, "Loss despite positive carry", "Borrow JPY 50,000,000 at 0.50%, convert at 98.00 JPY/AUD by dividing, invest in AUD at 4.50%, and convert back after one year at 92.00 JPY/AUD. Calculate the JPY profit or loss after repayment, retaining the sign.", "carry_profit", {"borrow":50000000,"spot":1/98,"target_rate":.045,"funding_rate":.005,"t":1,"future_spot":1/92}, 0, "JPY", edge=True)
add("carry-max-depreciation", 8, C, "Maximum target-currency depreciation", "A one-year trade funds at 2.00% and invests at 7.00%. The initial quote is 10.0000 target-currency units per funding-currency unit. Calculate the maximum percentage increase in this quote consistent with breaking even.", "carry_max_depreciation", {"spot":10,"target_rate":.07,"funding_rate":.02,"t":1}, 3, "%")
add("carry-target-rate", 8, C, "Required target interest rate", "Borrow USD 300,000, convert at 16.5000 target-currency units per USD, and expect to convert back after one year at 17.0000. The USD loan repayment will be USD 313,500. Calculate the target-currency interest rate required for exact break-even.", "carry_target_rate", {"ending_funding":313500,"future_spot":17,"borrow":300000,"spot":16.5,"t":1}, 3, "%")
add("carry-forward-hedged", 8, C, "Forward-hedged carry result", "Borrow EUR 1,000,000 at 3.00%, convert at 11.0000 SEK/EUR, and invest in SEK at 5.00%. A one-year forward lets the investor sell SEK at 11.213592 SEK/EUR. Calculate the hedged EUR profit after loan repayment.", "carry_profit", {"borrow":1000000,"spot":11,"target_rate":.05,"funding_rate":.03,"t":1,"future_spot":11.213592}, 2, "EUR", edge=True)
add("carry-two-period", 8, V, "Two-period carry trade", "Borrow USD 750,000 for two years at 4.00% annually, convert at 20.0000 target-currency units per USD, and invest at 8.00% annually. Convert the accumulated target currency back after two years at 21.5000 per USD. Calculate the USD profit after both investments and the loan compound annually.", "carry_profit", {"borrow":750000,"spot":20,"target_rate":(1.08**2-1)/2,"funding_rate":(1.04**2-1)/2,"t":2,"future_spot":21.5}, 2, "USD", layout="full")
add("carry-reverse-breakeven", 8, V, "Recover the future spot from target profit", "A trader borrows EUR 2,000,000 at 2.00%, converts at 25.0000 target-currency units per EUR, and invests for one year at 7.00%. The desired net profit after repaying the EUR loan is EUR 60,000. Calculate the required ending spot rate in target-currency units per EUR.", "carry_required_spot", {"borrow":2000000,"spot":25,"target_rate":.07,"funding_rate":.02,"desired_profit":60000,"t":1}, 6, "target per EUR", layout="full")

# 10. External flows, policy transmission, and crisis-warning metrics.
add("bop-offset", 9, E, "Balance-of-payments offset", "A country records a current-account deficit of USD 42 billion. Ignoring statistical discrepancies, calculate the required capital-account balance, with inflows positive.", "bop_offset", {"balance":-42}, 1, "USD bn")
add("reserve-months", 9, E, "Import cover", "Official foreign-exchange reserves are USD 96 billion and annual imports are USD 288 billion. Calculate reserves in months of import cover.", "reserve_months", {"reserves":96,"annual_imports":288}, 2, "months")
add("pass-through", 9, E, "Exchange-rate pass-through", "The domestic currency depreciates 8.00%. If the pass-through coefficient to domestic import prices is 0.50, calculate the percentage increase in import prices.", "pass_through", {"depreciation":8,"coefficient":.5}, 2, "%")
add("m2-reserves", 9, C, "Broad money to reserves", "Broad money M2 is LC 1,260 billion and central-bank foreign-exchange reserves are LC 315 billion at the current exchange rate. Calculate the M2-to-reserves ratio.", "m2_reserves", {"m2":1260,"reserves":315}, 2, "times")
add("terms-trade", 9, C, "Terms-of-trade index", "A country's export-price index is 112.0 and its import-price index is 105.0. Calculate its terms-of-trade index with 100 as the base.", "terms_trade", {"export_index":112,"import_index":105}, 2, "index points")
add("money-model", 9, C, "Pure monetary-model depreciation", "Domestic money supply grows 12.00% while foreign money supply grows 4.00%. Holding real output and money-demand conditions constant as in the pure monetary model, calculate the domestic currency's predicted depreciation against the foreign currency.", "monetary_depreciation", {"money_growth":12,"foreign_money_growth":4}, 2, "%")
add("external-debt-gdp", 9, C, "External debt ratio", "A country's short-term external debt is USD 135 billion and nominal GDP is USD 900 billion. Calculate short-term external debt as a percentage of GDP.", "debt_gdp", {"debt":135,"gdp":900}, 2, "%")
add("current-account-gdp", 9, C, "Current-account ratio", "A country records a current-account balance of -LC 84 billion and nominal GDP of LC 2,400 billion. Calculate the current-account balance as a percentage of GDP, retaining the sign.", "current_account_gdp", {"current_account":-84,"gdp":2400}, 2, "%")
add("reserve-decline", 9, V, "Reserve-loss warning metric", "Official reserves fall from USD 180 billion to USD 126 billion while monthly imports rise from USD 18 billion to USD 21 billion. Calculate the decline in months of import cover, defined as beginning cover minus ending cover.", "reserve_months", {"reserves":180,"annual_imports":18*12}, 3, "months", layout="full")
questions[-1]["answer"]["value"] = questions[-1]["answer"]["value"] - 126/(21*12)*12
questions[-1]["verification"]["computed"] = questions[-1]["answer"]["value"]
questions[-1]["audit"]["formula"] = "reserve_cover_decline"
questions[-1]["audit"]["inputs"].update({"ending_reserves":126,"ending_monthly_imports":21})
add("m2-reserve-deterioration", 9, V, "Deterioration in the M2-to-reserves ratio", "Broad money M2 rises from LC 900 billion to LC 1,080 billion while foreign-exchange reserves, measured in local currency, fall from LC 300 billion to LC 216 billion. Calculate the increase in the M2-to-reserves ratio, defined as ending ratio minus beginning ratio.", "m2_reserve_ratio_increase", {"beginning_m2":900,"ending_m2":1080,"beginning_reserves":300,"ending_reserves":216}, 2, "times", edge=True, layout="full")


CONCEPTS = [
    (E,"Quote convention",REFS[0],"A quote of USD/EUR = 1.0900 means:",["one euro costs 1.0900 US dollars.","one US dollar costs 1.0900 euros.","the euro is the price currency."],"The price currency is in the numerator and the base currency is in the denominator."),
    (E,"Bid and offer",REFS[0],"A client buying the base currency from a dealer transacts at the:",["offer.","bid.","midpoint by convention."],"The dealer sells the base currency at the offer."),
    (E,"Forward premium",REFS[3],"For a price/base quote, a positive forward-point quotation means the base currency trades:",["at a forward premium.","at a forward discount.","at spot with no carry."],"Positive points put the outright forward above spot."),
    (E,"CIRP",REFS[2],"Covered interest rate parity is enforced most directly by:",["arbitrage using spot, borrowing/lending, and a forward hedge.","a long-run goods-market adjustment only.","central-bank intervention in every currency pair."],"CIRP is a no-arbitrage relation based on tradable financial positions."),
    (E,"Absolute PPP",REFS[6],"Absolute purchasing power parity compares:",["the prices of an identical basket across countries.","only nominal interest rates.","the balance on the capital account."],"Absolute PPP is a price-level comparison for the same basket."),
    (E,"Balance of payments",REFS[9],"Ignoring statistical discrepancies, a current-account deficit must be offset by:",["a capital-account surplus.","another current-account deficit.","an identical fall in nominal GDP."],"The current and capital accounts sum to zero under the module's accounting identity."),
    (E,"Carry trade",REFS[8],"A conventional carry trade finances a position in a currency with:",["a lower interest rate and invests in one with a higher rate.","a higher interest rate and invests in one with a lower rate.","identical rates and no exchange-rate exposure."],"Positive carry comes from borrowing low and investing high, while retaining currency risk."),
    (E,"UIP",REFS[5],"Unlike CIRP, uncovered interest parity leaves the investor exposed to:",["the future spot exchange rate.","a contractually fixed forward rate.","no exchange-rate movement."],"UIP concerns an unhedged foreign investment."),
    (E,"Pass-through",REFS[9],"Incomplete exchange-rate pass-through means a 1% depreciation generally produces:",["less than a 1% rise in import prices.","exactly a 1% rise by identity.","a fall in import prices of more than 1%."],"The source notes that pricing behavior and margins can make pass-through incomplete."),
    (C,"Reciprocal spreads",REFS[0],"When a two-way exchange-rate quote is inverted, the reciprocal bid equals:",["one divided by the original offer.","one divided by the original bid.","the reciprocal of the midpoint only."],"Inversion reverses the sides: reciprocal bid is 1/original offer."),
    (C,"Triangular arbitrage",REFS[1],"A direct cross rate outside the executable synthetic bid-offer range permits:",["a closed sequence of currency trades with a locked profit before other costs.","only an unhedged UIP position.","a PPP adjustment that may take years."],"Executable inconsistencies among three exchange rates create triangular arbitrage."),
    (C,"Broken-date forwards",REFS[3],"When interpolating a broken-date forward from quoted forward points, the module's convention is to:",["linearly interpolate the points between adjacent standard maturities.","annualize each point quotation before interpolation.","interpolate reciprocal outright rates only."],"Forward points are term amounts and are interpolated directly."),
    (C,"Forward valuation",REFS[4],"To value a long base-currency forward before maturity, the offsetting transaction is normally:",["a sale of the base currency at the current forward bid.","a purchase of the base currency at the current forward offer.","a spot sale with no maturity matching."],"A long forward is closed by selling the same base amount for the same settlement date."),
    (C,"Bid-offer spread drivers",REFS[0],"Which combination is most likely to widen a client's FX bid-offer spread?",["A less liquid currency pair, a larger trade, and elevated market volatility","A major liquid pair during the London-New York overlap and a routine institutional size","Lower market volatility and a strong repeat-client relationship"],"Lower liquidity, harder-to-offset size, and higher volatility all tend to widen the quoted spread."),
    (C,"Relative PPP",REFS[6],"If foreign inflation exceeds domestic inflation, relative PPP predicts that a foreign/domestic quote will generally:",["increase as the foreign currency loses value.","decrease as the foreign currency gains value.","remain unchanged regardless of inflation."],"Higher foreign inflation implies depreciation of the foreign price currency in this quote orientation."),
    (C,"Fisher relation",REFS[7],"Under the approximate Fisher relation, a nominal rate is decomposed into:",["a real rate plus expected inflation.","a forward premium plus a current-account balance.","a spot rate minus realized inflation."],"The approximate Fisher equation is nominal rate = real rate + expected inflation."),
    (C,"Parity links",REFS[7],"If CIRP, UIP, and expected exchange-rate changes are mutually consistent, the forward rate is best interpreted as:",["an unbiased expected future spot rate under the parity assumptions, not a guaranteed realization.","a guaranteed future spot rate in the cash market.","independent of both countries' interest rates."],"The parity chain equates expected depreciation and forward premium under its assumptions."),
    (C,"Carry-trade risk",REFS[8],"A high-yield target currency can still produce a carry-trade loss when it:",["depreciates enough against the funding currency.","appreciates modestly against the funding currency.","is sold forward at a CIRP-consistent rate."],"Adverse spot movement can exceed the interest-rate advantage."),
    (C,"Capital flows",REFS[9],"A country with persistent current-account deficits is most dependent on:",["continued net capital inflows or reserve financing.","a permanently rising terms of trade by accounting identity.","zero foreign ownership of domestic assets."],"The external deficit must be financed through the capital account or reserves."),
    (C,"Monetary model",REFS[9],"In the pure monetary model, faster domestic money growth, other things equal, most directly implies:",["domestic price growth and currency depreciation under PPP.","a permanent real appreciation with unchanged prices.","no exchange-rate effect."],"The pure monetary model links relative money supplies to prices and the exchange rate."),
    (C,"Fiscal-monetary mix",REFS[9],"An expansionary fiscal policy combined with tight monetary policy is most likely to create:",["currency appreciation pressure through higher rates and capital inflows.","certain depreciation regardless of capital mobility.","no effect on the currency or interest rates."],"The source links the policy mix to higher interest rates and capital inflows, subject to context."),
    (C,"Intervention",REFS[9],"Sterilized foreign-exchange intervention differs from unsterilized intervention because it:",["offsets the domestic monetary-base effect with a domestic asset transaction.","must permanently change the money supply.","eliminates the need for foreign reserves."],"Sterilization neutralizes the intervention's monetary-base impact."),
    (C,"Capital controls",REFS[9],"Capital controls are most accurately described as:",["measures that restrict cross-border financial flows but can create distortions and evasion incentives.","a guarantee of long-run currency fair value.","the same mechanism as triangular arbitrage."],"The module discusses both their flow-management purpose and their costs."),
    (C,"Crisis warning",REFS[9],"Which development is the clearest deterioration in external liquidity?",["falling reserve import cover while short-term external debt rises.","rising reserves and a narrowing current-account deficit.","lower M2 relative to reserves with stable debt."],"Less reserve cover and more near-term foreign-currency debt weaken crisis resilience."),
    (V,"Quote-side arbitrage",REFS[1],"A triangular-arbitrage test must use:",["executable bids and offers for each direction of trade.","midpoints for all legs because spreads cancel.","only closing prices from the prior day."],"A supposed profit based on non-executable midpoints is not locked."),
    (V,"Forward MTM currency",REFS[4],"A forward stated as a price-currency notional should be valued by first:",["recovering the corresponding base-currency amount at the original contractual rate.","treating the price notional as though it were the base notional.","discounting the price notional without an offsetting contract."],"The offsetting forward must match the contract's base-currency amount."),
    (V,"PPP horizon",REFS[6],"PPP-based valuation is generally more defensible as:",["a long-run anchor than a precise short-run timing model.","a guaranteed one-day trading rule.","a replacement for executable bid-offer quotes."],"Goods-market adjustment and measurement frictions weaken short-horizon PPP forecasting."),
    (V,"Carry and CIRP",REFS[8],"If a carry trade is fully hedged at a forward rate exactly satisfying CIRP, its excess return before costs is expected to be:",["zero after financing is included.","the full nominal interest differential.","unbounded because the spot rate is irrelevant."],"CIRP makes the covered returns equal; transaction costs would generally reduce the outcome."),
    (V,"Crisis regime",REFS[9],"A fixed or tightly managed exchange rate is most vulnerable when:",["reserves are falling, domestic credit is expanding, and the currency is overvalued.","reserves are rising and monetary growth is restrained.","the current account improves while external debt falls."],"The combination signals pressure on the peg and reduced capacity to defend it."),
    (V,"Policy constraint",REFS[9],"With high capital mobility and a fixed exchange rate, independent monetary policy is constrained because:",["interest-rate divergence triggers capital flows that pressure the peg.","PPP prevents all capital flows.","forward markets cease to exist."],"The policy trilemma limits simultaneous exchange-rate fixing, capital mobility, and monetary autonomy."),
]


def concept_html(spec: dict[str, Any]) -> str:
    sheets: list[str] = []
    for page, start in enumerate(range(0, len(spec["questions"]), 2), 1):
        cards = []
        for q in spec["questions"][start:start + 2]:
            opts = "".join(f"<li><span>{chr(65+i)}.</span> {html.escape(option)}</li>" for i, option in enumerate(q["options"]))
            cards.append(f'<article class="card"><div class="meta"><b>Question {q["id"]}</b><span>{html.escape(q["difficulty"])}</span></div><h2>{html.escape(q["title"])}</h2><p>{html.escape(q["stem"])}</p><ol>{opts}</ol><div class="answer-line">Answer: ________</div></article>')
        sheets.append(f'<section class="sheet"><header>Economics LM1 · Concept Companion</header><main>{"".join(cards)}</main><footer>Question page {page}</footer></section>')
    rows = [f'<tr><td>{q["id"]}</td><td>{chr(65+q["answer_index"])}</td><td>{html.escape(q["rationale"])}</td></tr>' for q in spec["questions"]]
    for index in range(0, len(rows), 10):
        sheets.append(f'<section class="sheet key"><header>Economics LM1 · Answer Key</header><h1>Concept Companion Answer Key</h1><table><thead><tr><th>Q</th><th>Answer</th><th>Rationale</th></tr></thead><tbody>{"".join(rows[index:index+10])}</tbody></table><footer>Answer key {index//10+1}</footer></section>')
    css = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd;color:#111;font-family:'Times New Roman',serif}.sheet{width:210mm;height:297mm;margin:0 auto 8mm;background:#fff;padding:13mm 15mm 12mm;display:flex;flex-direction:column;page-break-after:always;overflow:hidden}.sheet header{border-bottom:1px solid #111;padding-bottom:3mm;font:700 9pt Arial,sans-serif;text-transform:uppercase;letter-spacing:.08em}.sheet footer{margin-top:auto;border-top:1px solid #777;padding-top:2mm;text-align:right;font:8pt Arial,sans-serif}.sheet main{display:grid;grid-template-rows:1fr 1fr;gap:7mm;flex:1;padding-top:7mm}.card{border:1.2px solid #111;padding:7mm;break-inside:avoid}.meta{display:flex;justify-content:space-between;font:8.5pt Arial,sans-serif;text-transform:uppercase}.card h2{font-size:14pt;margin:4mm 0 3mm}.card p{font-size:11pt;line-height:1.38;margin:0 0 4mm}.card ol{list-style:none;padding:0;margin:0}.card li{font-size:10.5pt;line-height:1.32;margin:2.6mm 0;padding-left:7mm;text-indent:-7mm}.card li span{font-weight:bold}.answer-line{margin-top:6mm;border-top:1px solid #aaa;padding-top:4mm;font:10pt Arial,sans-serif}.key h1{font-size:20pt;margin:8mm 0}.key table{border-collapse:collapse;width:100%;font-size:10pt;line-height:1.3}.key th,.key td{border:1px solid #777;padding:3mm;vertical-align:top}.key th{background:#eee;font-family:Arial,sans-serif}.key td:first-child,.key td:nth-child(2){text-align:center;width:12mm;font-weight:bold}@media print{body{background:#fff}.sheet{margin:0}}"""
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(spec["title"])}</title><style>{css}</style></head><body>{"".join(sheets)}</body></html>'


def validate() -> None:
    assert len(questions) == 100
    assert Counter(q["difficulty"] for q in questions) == {E: 30, C: 50, V: 20}
    per_block: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for q in questions: per_block[q["module"]][q["difficulty"]] += 1
    assert all(per_block[b] == {E: 3, C: 5, V: 2} for b in BLOCKS), per_block
    assert len(CONCEPTS) == 30
    assert Counter(row[0] for row in CONCEPTS) == {E: 9, C: 15, V: 6}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    validate()
    ordered = [q for difficulty in DIFFICULTIES for q in questions if q["difficulty"] == difficulty]
    for number, q in enumerate(ordered, 1): q["id"] = number
    coverage = [{"id": q["code"], "topic": q["title"], "source_ref": q["source_ref"], "edge": q["audit"]["edge"]} for q in ordered]
    numerical = {
        "title": "Economics LM1 - Currency Exchange Rates Numerical Workbook",
        "subtitle": "Original numerical practice | Currency Exchange Rates: Understanding Equilibrium Value",
        "disclaimer": "Not official CFA Institute material. Questions are original and numerically validated.",
        "source": {"file": SOURCE, "module": "Learning Module 1: Currency Exchange Rates: Understanding Equilibrium Value, printed pp. 3-80, PDF pp. 9-86"},
        "submodules": list(BLOCKS), "coverage": coverage, "questions": ordered,
    }
    concept_questions = []
    for number, (difficulty, title, ref, stem, options, rationale) in enumerate(CONCEPTS, 1):
        target = (number - 1) % 3
        balanced = options[1:]
        balanced.insert(target, options[0])
        concept_questions.append({"id": number, "difficulty": difficulty, "title": title, "source_ref": ref, "stem": stem, "options": balanced, "answer_index": target, "rationale": rationale})
    conceptual = {
        "title": "Economics LM1 - Currency Exchange Rates Concept Companion",
        "subtitle": "Original conceptual practice | Currency Exchange Rates: Understanding Equilibrium Value",
        "disclaimer": "Not official CFA Institute material. Questions are original and source-locked.",
        "source": numerical["source"], "questions": concept_questions,
    }
    NUM_JSON.write_text(json.dumps(numerical, indent=2, ensure_ascii=False) + "\n")
    CONCEPT_JSON.write_text(json.dumps(conceptual, indent=2, ensure_ascii=False) + "\n")
    CONCEPT_HTML.write_text(concept_html(conceptual))

    rows = [
        "# Currency Exchange Rates: Understanding Equilibrium Value - Source Audit", "",
        f"- Sole authority: `{SOURCE}`",
        "- Boundary: Economics Learning Module 1, printed pp. 3-80, PDF pp. 9-86",
        "- Extraction: page-aware `pdftotext -layout`; teaching text, exhibits, examples, summary, practice problems, and solutions reviewed",
        "- Numerical workbook: 100 questions; 30 Easy, 50 CFA-style exam level, 20 Very difficult",
        "- Concept companion: 30 questions; 9 Easy, 15 CFA-style exam level, 6 Very difficult", "",
        "## Module and LOS coverage", "",
        "| Numerical block | Official scope covered | Printed pages | Allocation |", "|---|---|---|---|",
        "| Spot Quote Mechanics | Quote convention, bid-offer spreads, transaction sides, reciprocal quotes | 4-8 | 3 Easy / 5 CFA / 2 Very difficult |",
        "| Cross Rates and Triangular Arbitrage | Cross-rate construction, executable sides, arbitrage routes and profits | 8-12 | 3 / 5 / 2 |",
        "| Covered Interest Rate Parity | Spot-forward-rate relation, implied rates, covered arbitrage | 13-16, 22-25 | 3 / 5 / 2 |",
        "| Forward Points and Broken Dates | Outrights, points, JPY scaling, linear interpolation | 13-16 | 3 / 5 / 2 |",
        "| Forward Contract Mark-to-Market | Offsetting side, settlement cash flow, discounting, notional convention | 16-20 | 3 / 5 / 2 |",
        "| Uncovered Interest Parity and Forecasts | Expected changes, exact forecasts, unhedged returns, forecast error | 21-28 | 3 / 5 / 2 |",
        "| Purchasing Power Parity and Fair Value | Absolute/relative PPP, exact/approximate forms, valuation gaps | 29-32 | 3 / 5 / 2 |",
        "| Fisher Relations and Linked Parity Conditions | Fisher effect, real-rate parity, parity chains | 32-37 | 3 / 5 / 2 |",
        "| Carry Trades | Funding/target legs, currency risk, break-even rates, covered outcome | 37-40 | 3 / 5 / 2 |",
        "| External Flows, Policy, and Crisis Metrics | BOP, capital flows, pass-through, monetary model, intervention and warning metrics | 40-63 | 3 / 5 / 2 |", "",
        "## Learning outcome statement trace", "",
        "| LOS | Required capability | Workbook coverage |", "|---|---|---|",
        "| 1 | Calculate/interpret spot or forward bid-offer spreads; explain spread drivers | Q1-Q3, Q31-Q35, Q81-Q82; C1-C2, C10, C14 |",
        "| 2 | Identify triangular arbitrage and calculate profit | Q4-Q6, Q36-Q40, Q83-Q84; C11, C25 |",
        "| 3 | Explain spot/forward rates and calculate forward premium or discount | Q8, Q10-Q12, Q46-Q50, Q87-Q88; C3, C12 |",
        "| 4 | Calculate forward-contract mark-to-market value | Q13-Q15, Q51-Q55, Q89-Q90; C13, C26 |",
        "| 5 | Explain covered/uncovered parity, forward parity, PPP, and international Fisher effect | Q7, Q9, Q16-Q24, Q41-Q45, Q56-Q70, Q85-Q96; C4-C5, C8, C15-C17 |",
        "| 6 | Describe relations among parity conditions | Q66-Q70, Q95-Q96; C17, C28 |",
        "| 7 | Evaluate current spot, forward, PPP, and UIP forecasts | Q17-Q18, Q20-Q21, Q56-Q60, Q62-Q63, Q91, Q93-Q94; C8, C15, C17, C27 |",
        "| 8 | Explain approaches to long-run exchange-rate fair value | Q19-Q21, Q61-Q65, Q93-Q94; C5, C15, C19, C27 |",
        "| 9 | Describe carry trades, link to UIP, and calculate profit | Q25-Q27, Q71-Q75, Q97-Q98; C7, C18, C28 |",
        "| 10 | Explain balance-of-payments flow effects | Q28, Q80; C6, C19 |",
        "| 11 | Explain monetary- and fiscal-policy effects | Q30, Q78; C9, C20-C21 |",
        "| 12 | Describe intervention/capital-control objectives and effectiveness | C22-C23, C30 |",
        "| 13 | Describe currency-crisis warning signs | Q29, Q76-Q77, Q79, Q99-Q100; C24, C29 |", "",
        "## Numerical coverage ledger", "", "| Q | Coverage ID | Block | Difficulty | Source | Edge |", "|---|---|---|---|---|---|",
    ]
    for q in ordered:
        rows.append(f'| {q["id"]} | {q["code"]} | {q["module"]} | {q["difficulty"]} | {q["source_ref"]} | {"Yes" if q["audit"]["edge"] else "No"} |')
    rows += ["", "## Conceptual coverage ledger", "", "| C | Topic | Difficulty | Source |", "|---|---|---|---|"]
    for q in concept_questions: rows.append(f'| C{q["id"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} |')
    rows += ["", "## Source-fidelity and solvability decisions", "",
        "- Every numerical item requests one finite scalar and states its sign/unit and rounding convention.",
        "- Purely qualitative material is tested in the separate concept companion; it is never encoded as an arbitrary number.",
        "- All reverse questions have closed-form solutions. No item requires iteration, calibration, optimization, simulation, or trial-and-guess.",
        "- Forward valuation uses the executable offsetting side and discounts only the price-currency settlement difference.",
        "- Broken-date forward points are interpolated directly, not annualized before interpolation.",
        "- The source's internally inconsistent carry-trade worked choice/arithmetic on printed pp. 39-40 was not reproduced; original scenarios follow the governing transaction cash flows and are independently verified.",
        "- Questions are original and do not copy official examples or end-of-module questions.", ""]
    AUDIT.write_text("\n".join(rows))
    for path in (NUM_JSON, CONCEPT_JSON, CONCEPT_HTML, AUDIT): print(f"wrote {path}")


if __name__ == "__main__":
    main()
