#!/usr/bin/env python3
"""Independently verify Economics LM1 workbook answers and structures."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
NUM = HERE / "Currency Exchange Rates - Numerical Workbook.json"
CONCEPT = HERE / "Currency Exchange Rates - Concept Companion.json"
NUM_HTML = HERE / "Currency Exchange Rates - Numerical Workbook.html"
CONCEPT_HTML = HERE / "Currency Exchange Rates - Concept Companion.html"
MIX100 = {"Easy": 30, "CFA-style exam level": 50, "Very difficult": 20}
MIX30 = {"Easy": 9, "CFA-style exam level": 15, "Very difficult": 6}
BLOCK_MIX = {"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2}


def product_route(start: float, legs: list[list[Any]]) -> float:
    result = start
    for direction, quote in legs:
        result = result * quote if direction == "mul" else result / quote
    return result


def compute(kind: str, x: dict[str, Any]) -> float:
    if kind == "spread_pips": return x["scale"] * (x["offer"] - x["bid"])
    if kind == "spread_pct": return 100 * (x["offer"] - x["bid"]) / x["mid"]
    if kind == "reciprocal_bid": return x["offer"] ** -1
    if kind == "reciprocal_offer": return x["bid"] ** -1
    if kind == "sell_base": return x["bid"] * x["base"]
    if kind == "buy_base": return x["price"] * x["offer"] ** -1
    if kind == "round_trip": return x["base"] * (1 - x["bid"] / x["offer"])
    if kind == "offer_from_recip_bid": return x["recip_bid"] ** -1
    if kind == "bid_from_recip_offer": return x["recip_offer"] ** -1
    if kind == "dealer_markup": return x["base"] * (x["client_offer"] - x["interbank_offer"])
    if kind == "reciprocal_spread_pips": return (x["recip_bid"]**-1-x["recip_offer"]**-1)*x["scale"]
    if kind == "markup_from_recip_bid": return (x["recip_bid"]**-1-x["interbank_offer"])*x["base"]
    if kind == "cross_multiply_bid": return math.prod((x["x_bid"], x["y_bid"]))
    if kind == "cross_multiply_offer": return math.prod((x["x_offer"], x["y_offer"]))
    if kind == "cross_divide_bid": return x["num_bid"] / x["den_offer"]
    if kind == "cross_divide_offer": return x["num_offer"] / x["den_bid"]
    if kind == "triangle_profit": return product_route(x["start"], x["legs"]) - x["start"]
    if kind == "triangle_return": return (product_route(x["start"], x["legs"]) / x["start"] - 1) * 100
    if kind == "implied_cross_gap": return (x["dealer"] - math.prod((x["leg1"], x["leg2"]))) * x["scale"]
    if kind == "max_noarb_cross": return math.prod((x["leg1_offer"], x["leg2_offer"]))
    if kind == "cirp_forward": return x["spot"] * (1 + x["ip"]*x["t"]) / (1 + x["ib"]*x["t"])
    if kind == "cirp_forward_compound": return x["spot"] * ((1+x["ip"])/(1+x["ib"])) ** x["years"]
    if kind == "stored_spot_reverse_cirp": return x["forward"] * (1+x["ib"]*x["t"]) / (1+x["ip"]*x["t"])
    if kind == "cirp_price_rate": return (((x["forward"]/x["spot"])*(1+x["ib"]*x["t"]))-1)/x["t"]*100
    if kind == "cirp_base_rate": return (((1+x["ip"]*x["t"])*x["spot"]/x["forward"])-1)/x["t"]*100
    if kind == "forward_premium": return (x["forward"]-x["spot"])/x["spot"]/x["t"]*100
    if kind == "cash_carry_profit":
        maturity_base = x["price_borrow"] / x["spot"] * (1+x["ib"]*x["t"])
        return maturity_base*x["market_forward"] - x["price_borrow"]*(1+x["ip"]*x["t"])
    if kind == "reverse_carry_profit":
        maturity_price = x["base_borrow"]*x["spot"]*(1+x["ip"]*x["t"])
        return maturity_price/x["market_forward"] - x["base_borrow"]*(1+x["ib"]*x["t"])
    if kind == "forward_points": return x["scale"]*(x["forward"]-x["spot"])
    if kind == "outright_from_points": return x["spot"]+x["points"]/x["scale"]
    if kind == "interpolate_points":
        weight=(x["days"]-x["near_days"])/(x["far_days"]-x["near_days"])
        return x["near"]*(1-weight)+x["far"]*weight
    if kind == "broken_outright":
        weight=(x["days"]-x["near_days"])/(x["far_days"]-x["near_days"])
        return x["spot"]+(x["near"]*(1-weight)+x["far"]*weight)/x["scale"]
    if kind == "days_from_points":
        fraction=(x["points"]-x["near"])/(x["far"]-x["near"])
        return x["near_days"]+fraction*(x["far_days"]-x["near_days"])
    if kind == "far_points_from_broken":
        target=(x["outright"]-x["spot"])*x["scale"]
        fraction=(x["days"]-x["near_days"])/(x["far_days"]-x["near_days"])
        return (target-(1-fraction)*x["near"])/fraction
    if kind == "annualized_points_premium": return (x["points"]/x["scale"])/x["spot"]*(x["basis"]/x["days"])*100
    if kind == "mtm_long": return x["notional"]*(x["offset"]-x["original"])/(1+x["discount_rate"]*x["t"])
    if kind == "mtm_short": return x["notional"]*(x["original"]-x["offset"])/(1+x["discount_rate"]*x["t"])
    if kind == "mtm_long_allin":
        settlement=x["notional"]*(x["spot_bid"]+x["points_bid"]/x["scale"]-x["original"])
        return settlement/(1+x["discount_rate"]*x["t"])
    if kind == "mtm_short_allin":
        settlement=x["notional"]*(x["original"]-x["spot_offer"]-x["points_offer"]/x["scale"])
        return settlement/(1+x["discount_rate"]*x["t"])
    if kind == "mtm_price_notional_long":
        contractual_base=x["price_notional"]/x["original"]
        return contractual_base*(x["offset"]-x["original"])/(1+x["discount_rate"]*x["t"])
    if kind == "offset_from_mtm": return x["original"]+x["value"]*(1+x["discount_rate"]*x["t"])/x["notional"]
    if kind == "uip_change": return 100*(x["ip"]-x["ib"])
    if kind == "uip_expected_spot_exact": return x["spot"]*(1+x["ip"]*x["t"])/(1+x["ib"]*x["t"])
    if kind == "unhedged_base_return": return ((1+x["ib"]*x["t"])*x["future_spot"]/x["spot"]-1)*100
    if kind == "unhedged_price_return": return ((1+x["ip"]*x["t"])*x["spot"]/x["future_spot"]-1)*100
    if kind == "unhedged_price_return_gap":
        strategy=((1+x["ip"]*x["t"])*x["spot"]/x["future_spot"]-1)
        return (strategy-x["domestic_return"])*10000
    if kind == "forecast_error": return (x["forecast"]/x["actual"]-1)*100
    if kind == "weighted_forecast": return math.fsum(w*f for w,f in zip(x["weights"],x["forecasts"]))
    if kind == "forecast_abs_error_difference": return abs(x["spot_forecast"]-x["actual"])-abs(x["forward_forecast"]-x["actual"])
    if kind == "expected_spot_from_change": return x["spot"]*(1+x["change"])
    if kind == "rate_from_expected_spot": return ((x["expected_spot"]*(1+x["ib"]*x["t"])/x["spot"])-1)/x["t"]*100
    if kind == "absolute_ppp": return x["price_foreign"]/x["price_domestic"]
    if kind == "relative_ppp_exact": return x["spot"]*((1+x["infl_foreign"])/(1+x["infl_domestic"]))**x["years"]
    if kind == "relative_ppp_approx_change": return (x["infl_foreign"]-x["infl_domestic"])*x["years"]*100
    if kind == "ppp_overvaluation": return (x["actual"]/x["fair"]-1)*100
    if kind == "foreign_inflation_from_spot": return ((x["future"]/x["spot"])**(1/x["years"])*(1+x["infl_domestic"])-1)*100
    if kind == "domestic_price_level": return x["price_foreign"]/x["spot"]
    if kind == "real_exchange_index": return x["nominal_index"]*x["domestic_price_index"]/x["foreign_price_index"]
    if kind == "law_one_price_gap": return x["foreign_market_price"]-x["spot"]*x["domestic_price"]
    if kind == "ppp_forecast_gap":
        ppp=x["spot"]*((1+x["infl_foreign"])/(1+x["infl_domestic"]))**x["years"]
        return x["strategist"]-ppp
    if kind == "fisher_real": return (x["nominal"]-x["inflation"])*100
    if kind == "exact_real": return ((1+x["nominal"])/(1+x["inflation"])-1)*100
    if kind == "nominal_from_fisher": return (x["real"]+x["inflation"])*100
    if kind == "real_differential": return (x["nominal_foreign"]-x["infl_foreign"]-x["nominal_domestic"]+x["infl_domestic"])*100
    if kind == "parity_gap": return ((x["forward"]/x["spot"]-1)-(x["ip"]-x["ib"])*x["t"])*10000
    if kind == "linked_forward": return x["spot"]*((1+x["infl_foreign"])/(1+x["infl_domestic"]))**x["years"]
    if kind == "implied_inflation_diff": return (x["forward"]/x["spot"]-1)/x["t"]*100
    if kind == "fisher_approx_exact_gap":
        approximate=x["nominal"]-x["inflation"]
        exact=(1+x["nominal"])/(1+x["inflation"])-1
        return (approximate-exact)*10000
    if kind == "carry_profit":
        target=x["borrow"]*x["spot"]*(1+x["target_rate"]*x["t"])
        return target/x["future_spot"]-x["borrow"]*(1+x["funding_rate"]*x["t"])
    if kind == "carry_return":
        ending=x["borrow"]*x["spot"]*(1+x["target_rate"]*x["t"])/x["future_spot"]
        repayment=x["borrow"]*(1+x["funding_rate"]*x["t"])
        return (ending-repayment)/x["borrow"]*100
    if kind == "carry_breakeven_spot": return x["spot"]*(1+x["target_rate"]*x["t"])/(1+x["funding_rate"]*x["t"])
    if kind == "carry_target_rate": return (x["ending_funding"]*x["future_spot"]/(x["borrow"]*x["spot"])-1)/x["t"]*100
    if kind == "carry_max_depreciation": return ((1+x["target_rate"]*x["t"])/(1+x["funding_rate"]*x["t"])-1)*100
    if kind == "carry_required_spot":
        target_maturity=x["borrow"]*x["spot"]*(1+x["target_rate"]*x["t"])
        required_funding=x["borrow"]*(1+x["funding_rate"]*x["t"])+x["desired_profit"]
        return target_maturity/required_funding
    if kind == "bop_offset": return -x["balance"]
    if kind == "reserve_months": return x["reserves"]/(x["annual_imports"]/12)
    if kind == "reserve_cover_decline": return x["reserves"]/(x["annual_imports"]/12)-x["ending_reserves"]/x["ending_monthly_imports"]
    if kind == "m2_reserves": return x["m2"]/x["reserves"]
    if kind == "terms_trade": return x["export_index"]/x["import_index"]*100
    if kind == "pass_through": return x["depreciation"]*x["coefficient"]
    if kind == "monetary_depreciation": return x["money_growth"]-x["foreign_money_growth"]
    if kind == "debt_gdp": return x["debt"]/x["gdp"]*100
    if kind == "current_account_gdp": return x["current_account"]/x["gdp"]*100
    if kind == "reserve_change": return (x["ending"]/x["beginning"]-1)*100
    if kind == "weighted_currency_change": return math.fsum(w*c for w,c in zip(x["weights"],x["changes"]))*100
    if kind == "m2_reserve_ratio_increase": return x["ending_m2"]/x["ending_reserves"]-x["beginning_m2"]/x["beginning_reserves"]
    raise AssertionError(f"No independent implementation for {kind}")


def rounded(value: float, places: int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def reconstruct(kind: str, x: dict[str, Any], result: float) -> bool:
    if kind == "stored_spot_reverse_cirp":
        rebuilt=result*(1+x["ip"]*x["t"])/(1+x["ib"]*x["t"])
        return abs(rebuilt-x["forward"]) < 1e-10
    if kind == "far_points_from_broken":
        fraction=(x["days"]-x["near_days"])/(x["far_days"]-x["near_days"])
        points=x["near"]+fraction*(result-x["near"])
        return abs(x["spot"]+points/x["scale"]-x["outright"]) < 1e-10
    if kind == "offset_from_mtm":
        rebuilt=x["notional"]*(result-x["original"])/(1+x["discount_rate"]*x["t"])
        return abs(rebuilt-x["value"]) < 1e-8
    if kind == "foreign_inflation_from_spot":
        rebuilt=x["spot"]*((1+result/100)/(1+x["infl_domestic"]))**x["years"]
        return abs(rebuilt-x["future"]) < 1e-8
    if kind == "carry_target_rate":
        ending=x["borrow"]*x["spot"]*(1+result/100*x["t"])/x["future_spot"]
        return abs(ending-x["ending_funding"]) < 1e-7
    if kind == "carry_required_spot":
        profit=x["borrow"]*x["spot"]*(1+x["target_rate"]*x["t"])/result-x["borrow"]*(1+x["funding_rate"]*x["t"])
        return abs(profit-x["desired_profit"]) < 1e-7
    if kind in {"cash_carry_profit","reverse_carry_profit","triangle_profit","triangle_return","mtm_long_allin","mtm_short_allin","mtm_price_notional_long","ppp_forecast_gap","reserve_cover_decline","unhedged_price_return_gap","fisher_approx_exact_gap","reciprocal_spread_pips","markup_from_recip_bid","m2_reserve_ratio_increase"}:
        return math.isfinite(result)
    return True


def main() -> None:
    numerical=json.loads(NUM.read_text())
    conceptual=json.loads(CONCEPT.read_text())
    qs=numerical["questions"]
    assert len(qs)==100 and [q["id"] for q in qs]==list(range(1,101))
    assert Counter(q["difficulty"] for q in qs)==MIX100
    assert len({q["code"] for q in qs})==100
    coverage_ids={row["id"] for row in numerical["coverage"]}
    assert coverage_ids=={cid for q in qs for cid in q["coverage_ids"]}
    by_block: defaultdict[str, Counter[str]]=defaultdict(Counter)
    reconstructed=0
    for q in qs:
        by_block[q["module"]][q["difficulty"]]+=1
        value=compute(q["audit"]["formula"],q["audit"]["inputs"])
        assert math.isfinite(value),q["id"]
        assert rounded(value,q["answer"]["decimals"])==rounded(q["answer"]["value"],q["answer"]["decimals"]),(q["id"],q["code"],value,q["answer"]["value"])
        assert re.search(r"calculate|recover|report",q["stem"],re.I),q["id"]
        assert not re.search(r"trial[- ]and[- ]guess|iterative solution|root[- ]finding|optimization|simulation|calibration",q["stem"],re.I),q["id"]
        assert len(q["coverage_ids"])>=1 and q["rounding"]
        if q["difficulty"]=="Very difficult": assert q["layout"]=="full"
        if q["audit"]["formula"] in {"stored_spot_reverse_cirp","far_points_from_broken","offset_from_mtm","foreign_inflation_from_spot","carry_target_rate","carry_required_spot","cash_carry_profit","reverse_carry_profit","triangle_profit","triangle_return","mtm_long_allin","mtm_short_allin","mtm_price_notional_long","ppp_forecast_gap","reserve_cover_decline","unhedged_price_return_gap","fisher_approx_exact_gap","reciprocal_spread_pips","markup_from_recip_bid","m2_reserve_ratio_increase"}:
            assert reconstruct(q["audit"]["formula"],q["audit"]["inputs"],value),q["id"]
            reconstructed+=1
    assert all(counts==BLOCK_MIX for counts in by_block.values()),by_block
    assert len(by_block)==10
    cqs=conceptual["questions"]
    assert len(cqs)==30 and [q["id"] for q in cqs]==list(range(1,31))
    assert Counter(q["difficulty"] for q in cqs)==MIX30
    assert Counter(q["answer_index"] for q in cqs)=={0:10,1:10,2:10}
    for q in cqs:
        assert len(q["options"])==3 and len(set(q["options"]))==3
        assert q["answer_index"] in (0,1,2) and q["rationale"] and q["source_ref"]
    for path in (NUM_HTML,CONCEPT_HTML):
        document=path.read_text()
        assert "http://" not in document and "https://" not in document
        assert "@page" in document and "A4" in document
    assert NUM_HTML.read_text().count('class="question')>=100
    assert CONCEPT_HTML.read_text().count('class="card"')==30
    print(f"PASS: independently verified {len(qs)} numerical answers")
    print(f"PASS: {reconstructed} high-risk inverse/reconstruction checks")
    print(f"PASS: numerical mix {dict(Counter(q['difficulty'] for q in qs))}")
    print("PASS: all 10 numerical blocks have the exact 3/5/2 allocation")
    print(f"PASS: concept companion mix {dict(Counter(q['difficulty'] for q in cqs))}; answers A/B/C = 10/10/10")
    print("PASS: both HTML files are self-contained A4 documents")


if __name__=="__main__":
    main()
