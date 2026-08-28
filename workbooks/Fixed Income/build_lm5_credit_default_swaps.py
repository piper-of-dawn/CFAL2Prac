#!/usr/bin/env python3
"""Build Fixed Income LM5 Credit Default Swaps workbooks."""

from __future__ import annotations

import html
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "workbooks/Fixed Income"
NUM_JSON = OUT / "Credit Default Swaps - Numerical Workbook.json"
CONCEPT_JSON = OUT / "Credit Default Swaps - Concept Companion.json"
CONCEPT_HTML = OUT / "Credit Default Swaps - Concept Companion.html"
AUDIT = OUT / "Credit Default Swaps - Source Audit.md"
SOURCE = "PDF/CFAOfficial/CFA L2 FI.pdf"

DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
E, C, V = DIFFICULTIES
BLOCKS = (
    "Contract Cash Flows and Settlement",
    "Index CDS Exposures",
    "Hazard Rates, Survival, and Expected Loss",
    "CDS Spreads, Upfront Premiums, and Prices",
    "Mark-to-Market and Monetizing Positions",
    "Credit-Curve, Basis, and Relative-Value Trades",
)
REFS = (
    "LM5 printed pp. 275-282, PDF pp. 283-290",
    "LM5 printed pp. 277-284, PDF pp. 285-292",
    "LM5 printed pp. 285-288, PDF pp. 293-296",
    "LM5 printed pp. 288-290, PDF pp. 296-298",
    "LM5 printed pp. 290-292, PDF pp. 298-300",
    "LM5 printed pp. 292-300, PDF pp. 300-308",
)


def calc(kind: str, x: dict[str, Any]) -> float:
    if kind == "annual_coupon": return x["notional"] * x["coupon"]
    if kind == "lgd_pct": return (1 - x["recovery"]) * 100
    if kind == "payout": return x["notional"] * (1 - x["recovery"])
    if kind == "ctd_recovery": return min(x["eligible_prices"]) * 100
    if kind == "cash_total": return x["notional"] * (1 - x["ctd_recovery"]) + x["bond_face"] * x["bond_price"]
    if kind == "cash_advantage": return calc("cash_total", x) - x["notional"]
    if kind == "combined_recovery": return x["bond_face"] * x["bond_price"] + x["cds_notional"] * (1 - x["auction_recovery"])
    if kind == "net_credit_loss":
        bond_loss = x["bond_face"] * (1 - x["bond_recovery"])
        cds_payout = x["cds_notional"] * (1 - x["auction_recovery"])
        return bond_loss - cds_payout
    if kind == "coupon_until_event": return x["notional"] * x["coupon"] * x["months"] / 12

    if kind == "index_weight": return 100 / x["names"]
    if kind == "index_name_notional": return x["index_notional"] / x["names"]
    if kind == "remaining_index_notional": return x["index_notional"] * (1 - x["defaults"] / x["names"])
    if kind == "net_name_exposure": return x["index_notional"] / x["names"] - x["single_name_hedge"]
    if kind == "hedged_pct": return x["single_name_hedge"] / (x["index_notional"] / x["names"]) * 100
    if kind == "index_default_payout": return x["index_notional"] / x["names"] * (1 - x["recovery"])
    if kind == "remaining_coupon": return calc("remaining_index_notional", x) * x["coupon"]
    if kind == "multi_index_payout": return sum(x["index_notional"] / x["names"] * (1-r) for r in x["recoveries"])
    if kind == "net_index_loss":
        gross = sum(x["index_notional"] / x["names"] * (1-r) for r in x["recoveries"])
        hedge = sum(n * (1-r) for n, r in zip(x["hedges"], x["recoveries"]))
        return gross - hedge

    if kind == "spread_from_pd": return x["pd"] * (1 - x["recovery"]) * 10000
    if kind == "survival_one": return (1 - x["hazard"]) * 100
    if kind == "expected_loss": return x["exposure"] * x["pd"] * (1 - x["recovery"])
    if kind == "survival_multi": return math.prod(1-h for h in x["hazards"]) * 100
    if kind == "default_multi": return (1 - math.prod(1-h for h in x["hazards"])) * 100
    if kind == "unconditional_year_default": return math.prod(1-h for h in x["prior_hazards"]) * x["hazard"] * 100
    if kind == "discounted_el": return x["exposure"] * x["pd"] * (1-x["recovery"]) / (1+x["risk_free"]) ** x["time"]
    if kind == "cva_sum":
        survival = 1.0
        total = 0.0
        for year, hazard in enumerate(x["hazards"], 1):
            total += x["exposure"] * survival * hazard * (1-x["recovery"]) / (1+x["risk_free"]) ** year
            survival *= 1-hazard
        return total
    if kind == "risky_upfront":
        survival = 1.0
        protection = 0.0
        premium = 0.0
        for year, hazard in enumerate(x["hazards"], 1):
            df = (1+x["risk_free"]) ** -year
            protection += x["notional"] * survival * hazard * (1-x["recovery"]) * df
            survival *= 1-hazard
            premium += x["notional"] * x["coupon"] * survival * df
        return protection - premium

    if kind == "upfront_pct": return (x["spread_bp"] - x["coupon_bp"]) * x["duration"] / 100
    if kind == "cds_price": return 100 - calc("upfront_pct", x)
    if kind == "spread_from_upfront": return x["coupon_bp"] + x["upfront_pct"] * 100 / x["duration"]
    if kind == "dollar_upfront": return calc("upfront_pct", x) / 100 * x["notional"]
    if kind == "duration_from_upfront": return x["upfront_pct"] * 100 / (x["spread_bp"] - x["coupon_bp"])
    if kind == "coupon_from_price": return x["spread_bp"] - (100-x["price"]) * 100 / x["duration"]
    if kind == "pd_from_spread": return x["spread_bp"] / 10000 / (1-x["recovery"]) * 100
    if kind == "pd_from_price":
        spread = x["coupon_bp"] + (100-x["price"]) * 100 / x["duration"]
        return spread / 10000 / (1-x["recovery"]) * 100
    if kind == "recovery_from_price":
        spread = x["coupon_bp"] + (100-x["price"]) * 100 / x["duration"]
        return (1 - spread/10000/x["pd"]) * 100

    if kind == "buyer_pnl": return (x["ending_spread_bp"]-x["starting_spread_bp"]) / 10000 * x["duration"] * x["notional"]
    if kind == "seller_pnl": return -calc("buyer_pnl", x)
    if kind == "price_change_pct": return (x["ending_spread_bp"]-x["starting_spread_bp"]) * x["duration"] / 100
    if kind == "notional_from_pnl": return x["pnl"] / ((x["ending_spread_bp"]-x["starting_spread_bp"])/10000*x["duration"])
    if kind == "duration_from_pnl": return x["pnl"] / ((x["ending_spread_bp"]-x["starting_spread_bp"])/10000*x["notional"])
    if kind == "duration_from_abs_pnl": return x["pnl"] / (abs(x["ending_spread_bp"]-x["starting_spread_bp"])/10000*x["notional"])
    if kind == "ending_spread_from_pnl": return x["starting_spread_bp"] + x["pnl"] / (x["duration"]*x["notional"]) * 10000
    if kind == "long_short_pnl":
        buy = (x["buy_end"]-x["buy_start"])/10000*x["buy_duration"]*x["buy_notional"]
        sell = (x["sell_start"]-x["sell_end"])/10000*x["sell_duration"]*x["sell_notional"]
        return buy + sell
    if kind == "hedged_residual_pnl":
        cds = (x["ending_spread_bp"]-x["starting_spread_bp"])/10000*x["cds_duration"]*x["notional"]
        bond = -(x["ending_spread_bp"]-x["starting_spread_bp"])/10000*x["bond_duration"]*x["notional"]
        return cds + bond

    if kind == "bond_credit_spread": return (x["bond_yield"]-x["reference_rate"]) * 10000
    if kind == "basis_bp": return x["cds_spread_bp"] - calc("bond_credit_spread", x)
    if kind == "relative_spread_change": return (x["a_end"]-x["b_end"]) - (x["a_start"]-x["b_start"])
    if kind == "basis_profit_pct": return (calc("bond_credit_spread", x)-x["cds_spread_bp"]) / 100
    if kind == "basis_profit_dollar": return calc("basis_profit_pct", x)/100*x["notional"]
    if kind == "curve_slope": return x["long_spread_bp"]-x["short_spread_bp"]
    if kind == "curve_slope_change": return (x["long_end"]-x["short_end"])-(x["long_start"]-x["short_start"])
    if kind == "duration_balanced_notional": return x["long_notional"]*x["long_duration"]/x["short_duration"]
    if kind == "index_component_convergence": return (x["component_cost_bp"]-x["index_cost_bp"]-x["costs_bp"])/10000*x["notional"]
    raise KeyError(kind)


questions: list[dict[str, Any]] = []


def add(code: str, block: int, difficulty: str, title: str, stem: str, kind: str,
        inputs: dict[str, Any], decimals: int, unit: str, *, edge: bool = False,
        layout: str = "half") -> None:
    value = calc(kind, inputs)
    questions.append({
        "code": code, "module": BLOCKS[block], "title": title, "difficulty": difficulty,
        "coverage_ids": [code], "source_ref": REFS[block], "stem": stem, "exhibit": None,
        "rounding": f"Round to {decimals} decimal place{'s' if decimals != 1 else ''}.",
        "answer": {"value": value, "decimals": decimals, "unit": unit},
        "verification": {"computed": value, "method": f"Builder calculation: {kind}"},
        "layout": layout, "working_lines": 22 if layout == "full" else 10,
        "audit": {"formula": kind, "inputs": inputs, "edge": edge},
    })


# Block 1: contract cash flows and settlement.
add("annual-standard-coupon",0,E,"Annual CDS coupon","A five-year investment-grade CDS has USD 8,000,000 notional and a standardized annual coupon of 1.00%. Calculate the annual coupon payment while the contract remains outstanding.","annual_coupon",{"notional":8_000_000,"coupon":.01},2,"USD")
add("loss-given-default",0,E,"Loss given default","A CDS auction establishes a recovery rate of 37.00%. Calculate loss given default as a percentage of notional.","lgd_pct",{"recovery":.37},2,"%")
add("cash-settlement-payout",0,E,"Cash-settlement payout","A CDS has EUR 12,000,000 notional. The auction recovery rate is 42.00%. Calculate the cash-settlement payment from protection seller to protection buyer.","payout",{"notional":12_000_000,"recovery":.42},2,"EUR")
add("ctd-recovery-rate",0,C,"Cheapest-to-deliver recovery rate","Following a credit event, eligible senior unsecured obligations trade at 46%, 39%, and 43% of par. Calculate the recovery rate used for CDS settlement.","ctd_recovery",{"eligible_prices":[.46,.39,.43]},2,"% of par",edge=True)
add("cash-settlement-total",0,C,"Combined cash-settlement proceeds","An investor owns USD 10,000,000 face of an eligible bond trading at 48% of par and also owns USD 10,000,000 of CDS protection. The auction recovery rate, set by a cheaper eligible obligation, is 40%. If the investor cash settles the CDS and sells the bond, calculate total proceeds.","cash_total",{"notional":10_000_000,"ctd_recovery":.40,"bond_face":10_000_000,"bond_price":.48},2,"USD",edge=True)
add("cash-physical-advantage",0,C,"Cash versus physical settlement advantage","An investor owns GBP 6,000,000 face of an eligible bond trading at 52% of par and holds GBP 6,000,000 CDS protection. The auction recovery rate is 44%. Calculate cash-settlement proceeds minus physical-settlement proceeds.","cash_advantage",{"notional":6_000_000,"ctd_recovery":.44,"bond_face":6_000_000,"bond_price":.52},2,"GBP",edge=True)
add("auction-payout",0,C,"Auction-based settlement","A credit event occurs on a CDS with CAD 15,000,000 notional. The auction price of the cheapest-to-deliver obligation is 31.50 per 100 par. Calculate the CDS cash payout.","payout",{"notional":15_000_000,"recovery":.315},2,"CAD")
add("combined-bond-cds-recovery",0,C,"Partially hedged recovery","An investor owns USD 20,000,000 face of a defaulted bond now worth 35% of par and has USD 12,000,000 CDS protection. The CDS auction recovery rate is 30%. Calculate combined proceeds from selling the bond and cash settling the CDS.","combined_recovery",{"bond_face":20_000_000,"bond_price":.35,"cds_notional":12_000_000,"auction_recovery":.30},2,"USD")
add("settlement-seniority-selection",0,V,"Settlement with seniority constraints","A CDS reference obligation is senior unsecured. After default, available bonds are: senior secured at 58% of par, senior unsecured at 41%, another senior unsecured at 36%, and subordinated unsecured at 22%. An investor owns USD 9,000,000 face of the 41%-priced senior unsecured bond and matching CDS protection. Using only deliverable obligations of equal or higher seniority and the cheapest-to-deliver rule, calculate cash-settlement proceeds minus physical-settlement proceeds.","cash_advantage",{"notional":9_000_000,"ctd_recovery":.36,"bond_face":9_000_000,"bond_price":.41},2,"USD",edge=True,layout="full")
add("partial-hedge-residual-loss",0,V,"Residual loss with mismatched recovery","An investor owns EUR 25,000,000 face of a bond that recovers 46% of par after default and holds EUR 18,000,000 CDS protection. The CDS auction recovery rate is 38%. Calculate the investor's net credit loss after applying the CDS payout to the bond loss.","net_credit_loss",{"bond_face":25_000_000,"bond_recovery":.46,"cds_notional":18_000_000,"auction_recovery":.38},2,"EUR",edge=True,layout="full")

# Block 2: index CDS exposures.
add("index-equal-weight",1,E,"Equal index weight","A CDS index contains 125 equally weighted reference entities. Calculate each entity's percentage weight.","index_weight",{"names":125},3,"%")
add("index-name-notional",1,E,"Notional per index name","An investor sells USD 500,000,000 protection using an equally weighted 125-name CDS index. Calculate the notional credit exposure to one constituent.","index_name_notional",{"index_notional":500_000_000,"names":125},2,"USD")
add("index-remaining-one-default",1,E,"Remaining index notional","A USD 240,000,000 equally weighted 100-name index experiences one constituent default. Calculate the index notional remaining after that name is removed.","remaining_index_notional",{"index_notional":240_000_000,"names":100,"defaults":1},2,"USD")
add("index-net-name-exposure",1,C,"Net constituent exposure","An investor sells USD 625,000,000 protection through a 125-name equally weighted index and buys USD 3,500,000 single-name protection on one constituent. Calculate net notional credit exposure to that constituent.","net_name_exposure",{"index_notional":625_000_000,"names":125,"single_name_hedge":3_500_000},2,"USD")
add("index-percent-hedged",1,C,"Percentage of constituent hedged","An investor sells EUR 300,000,000 protection through a 75-name equally weighted index and buys EUR 2,600,000 single-name protection on one constituent. Calculate the percentage of that constituent exposure hedged.","hedged_pct",{"index_notional":300_000_000,"names":75,"single_name_hedge":2_600_000},2,"%")
add("index-default-payout",1,C,"Index payout for one default","A 100-name equally weighted high-yield CDS index has USD 400,000,000 notional. One constituent defaults and its auction recovery rate is 25%. Calculate the protection payment attributable to that constituent.","index_default_payout",{"index_notional":400_000_000,"names":100,"recovery":.25},2,"USD")
add("index-three-defaults",1,C,"Notional after multiple defaults","A 125-name equally weighted index begins with EUR 750,000,000 notional. Three constituents subsequently default and are removed. Calculate the remaining index notional.","remaining_index_notional",{"index_notional":750_000_000,"names":125,"defaults":3},2,"EUR")
add("index-coupon-after-defaults",1,C,"Coupon on reduced index notional","A 100-name CDS index starts with USD 1,000,000,000 notional and a standardized 5.00% annual coupon. Four constituents default and are removed. Calculate the annual coupon on the remaining index notional.","remaining_coupon",{"index_notional":1_000_000_000,"names":100,"defaults":4,"coupon":.05},2,"USD")
add("index-multiple-recoveries",1,V,"Payout for multiple index defaults","A 125-name equally weighted CDS index has EUR 625,000,000 notional. Three constituents default with auction recovery rates of 20%, 35%, and 50%. Calculate the aggregate protection payment across the three names.","multi_index_payout",{"index_notional":625_000_000,"names":125,"recoveries":[.20,.35,.50]},2,"EUR",layout="full")
add("index-multi-name-hedge",1,V,"Residual loss after single-name hedges","An investor sells USD 480,000,000 protection through a 100-name equally weighted index. Two names default with recovery rates of 25% and 40%. Before default, the investor bought single-name protection of USD 3,000,000 and USD 2,000,000 on those names, respectively. Calculate the net payout the investor must make after receiving the single-name hedge payments.","net_index_loss",{"index_notional":480_000_000,"names":100,"recoveries":[.25,.40],"hedges":[3_000_000,2_000_000]},2,"USD",layout="full")

# Block 3: hazard rates, survival, and expected loss.
add("one-period-fair-spread",2,E,"One-period CDS spread","A one-year CDS has a 2.50% probability of default and an expected recovery rate of 40%. Ignoring time value, calculate the approximate fair CDS spread.","spread_from_pd",{"pd":.025,"recovery":.40},1,"bp")
add("one-period-survival",2,E,"One-period survival probability","A borrower's one-year hazard rate is 3.20%. Calculate the conditional probability of survival for the year.","survival_one",{"hazard":.032},2,"%")
add("one-period-expected-loss",2,E,"Expected credit loss","Expected exposure is USD 7,500,000, one-year probability of default is 1.80%, and recovery rate is 45%. Calculate expected loss before discounting.","expected_loss",{"exposure":7_500_000,"pd":.018,"recovery":.45},2,"USD")
add("multi-year-survival",2,C,"Cumulative survival probability","Annual conditional hazard rates for Years 1-3 are 1.00%, 1.60%, and 2.20%. Calculate the probability of surviving through Year 3.","survival_multi",{"hazards":[.01,.016,.022]},3,"%")
add("multi-year-default",2,C,"Cumulative probability of default","A borrower has a constant annual hazard rate of 2.40% for five years. Calculate the probability of default at some point during the five years.","default_multi",{"hazards":[.024]*5},3,"%")
add("third-year-unconditional-default",2,C,"Unconditional Year 3 default probability","Conditional hazard rates are 1.20% in Year 1, 1.80% in Year 2, and 2.50% in Year 3. Calculate the unconditional probability that default occurs specifically during Year 3.","unconditional_year_default",{"prior_hazards":[.012,.018],"hazard":.025},3,"%")
add("discounted-expected-loss",2,C,"Present value of expected loss","A one-period exposure of EUR 10,000,000 has a 3.00% probability of default, a 35% recovery rate, and settlement in two years. Discount at a 2.00% annual risk-free rate. Calculate the present value of expected loss.","discounted_el",{"exposure":10_000_000,"pd":.03,"recovery":.35,"risk_free":.02,"time":2},2,"EUR")
add("three-year-cva",2,C,"Three-year credit valuation adjustment","A constant USD 6,000,000 exposure has annual conditional hazard rates of 1.00%, 1.50%, and 2.00%, a 40% recovery rate, and a 3.00% annual risk-free discount rate. Assume default occurs only at each year-end. Calculate the sum of discounted expected losses over three years.","cva_sum",{"exposure":6_000_000,"hazards":[.01,.015,.02],"recovery":.40,"risk_free":.03},2,"USD")
add("five-year-cumulative-hazard",2,V,"Cumulative default with changing hazards","A five-year CDS has annual conditional hazard rates of 0.80%, 1.20%, 1.90%, 2.80%, and 4.00%. Calculate the probability of default at some point through Year 5 using full-precision survival probabilities.","default_multi",{"hazards":[.008,.012,.019,.028,.04]},4,"%",layout="full")
add("protection-minus-premium-leg",2,V,"Discrete protection and premium legs","A three-year CDS has USD 5,000,000 notional, a 1.00% annual coupon, annual conditional hazard rates of 1.50%, 2.00%, and 3.00%, a 40% recovery rate, and a 2.50% annual risk-free rate. Assume default can occur only at year-end; the protection leg pays then, and each annual coupon is paid only if the entity survives that year-end. Calculate PV(protection leg) minus PV(premium leg).","risky_upfront",{"notional":5_000_000,"coupon":.01,"hazards":[.015,.02,.03],"recovery":.40,"risk_free":.025},2,"USD",layout="full")

# Block 4: spread/upfront/price conventions.
add("upfront-premium-basic",3,E,"Approximate upfront premium","A CDS spread is 180 bp, its standardized coupon is 100 bp, and effective duration is 4.0 years. Calculate the approximate upfront premium as a percentage of notional.","upfront_pct",{"spread_bp":180,"coupon_bp":100,"duration":4},2,"%")
add("cds-price-basic",3,E,"CDS price from upfront premium","A high-yield CDS has a 650 bp spread, a 500 bp standardized coupon, and duration of 5.0 years. Calculate its approximate price per 100 par.","cds_price",{"spread_bp":650,"coupon_bp":500,"duration":5},2,"per 100 par")
add("spread-from-upfront-basic",3,E,"Spread from an upfront premium","An investment-grade CDS has a 100 bp coupon, duration of 4.5 years, and a 2.25% upfront premium paid by the protection buyer. Calculate the approximate CDS spread.","spread_from_upfront",{"coupon_bp":100,"duration":4.5,"upfront_pct":2.25},1,"bp")
add("dollar-upfront",3,C,"Dollar upfront payment","A CDS has USD 14,000,000 notional, a 425 bp spread, a 500 bp standardized coupon, and 3.6-year duration. Calculate the signed upfront payment from the protection buyer's perspective; a negative answer means the seller pays the buyer.","dollar_upfront",{"notional":14_000_000,"spread_bp":425,"coupon_bp":500,"duration":3.6},2,"USD",edge=True)
add("negative-upfront-price",3,C,"Price above par","A CDS has a 70 bp spread, a 100 bp standardized coupon, and duration of 4.2 years. Calculate the approximate CDS price per 100 par.","cds_price",{"spread_bp":70,"coupon_bp":100,"duration":4.2},3,"per 100 par",edge=True)
add("recover-duration",3,C,"Duration implied by upfront premium","A CDS spread is 720 bp, its standardized coupon is 500 bp, and the protection buyer pays an 11.00% upfront premium. Calculate the effective duration used in the approximation.","duration_from_upfront",{"spread_bp":720,"coupon_bp":500,"upfront_pct":11},2,"years")
add("recover-fixed-coupon",3,C,"Recover the standardized coupon","A CDS has a 360 bp spread, an approximate price of 89.60 per 100 par, and effective duration of 4.0 years. Calculate the fixed annual coupon in basis points.","coupon_from_price",{"spread_bp":360,"price":89.6,"duration":4},1,"bp")
add("pd-from-market-spread",3,C,"Default probability from spread","A one-period CDS spread is 210 bp and expected recovery is 30%. Using spread ≈ probability of default × loss given default, calculate the implied probability of default.","pd_from_spread",{"spread_bp":210,"recovery":.30},3,"%")
add("pd-from-cds-price",3,V,"Default probability implied by CDS price","A one-period CDS is quoted at 96.40 per 100 par, has a 100 bp standardized coupon and 4.0-year duration, and expected recovery is 40%. First infer the spread from the price and then use spread ≈ probability of default × loss given default. Calculate the implied probability of default.","pd_from_price",{"price":96.4,"coupon_bp":100,"duration":4,"recovery":.40},3,"%",layout="full")
add("recovery-from-price-pd",3,V,"Recovery rate implied by price and default risk","A one-period CDS is quoted at 92.50 per 100 par, has a 500 bp standardized coupon and 5.0-year duration, and probability of default is 12.50%. Infer the spread from the CDS price and then calculate the implied recovery rate using spread ≈ probability of default × loss given default.","recovery_from_price",{"price":92.5,"coupon_bp":500,"duration":5,"pd":.125},3,"%",layout="full")

# Block 5: mark-to-market and monetization.
add("buyer-profit-widening",4,E,"Protection buyer gain","An investor buys USD 10,000,000 CDS protection. The spread widens from 240 bp to 310 bp and current duration is 4.0 years. Calculate the buyer's approximate gain.","buyer_pnl",{"starting_spread_bp":240,"ending_spread_bp":310,"duration":4,"notional":10_000_000},2,"USD")
add("seller-profit-narrowing",4,E,"Protection seller gain","An investor sells EUR 6,000,000 CDS protection. The spread narrows from 190 bp to 140 bp and current duration is 3.5 years. Calculate the seller's approximate gain.","seller_pnl",{"starting_spread_bp":190,"ending_spread_bp":140,"duration":3.5,"notional":6_000_000},2,"EUR")
add("cds-price-change",4,E,"Approximate CDS price change","A CDS spread widens by 85 bp and its current duration is 4.6 years. Calculate the approximate percentage price change for the protection buyer.","price_change_pct",{"starting_spread_bp":200,"ending_spread_bp":285,"duration":4.6},2,"%")
add("buyer-loss-narrowing",4,C,"Protection buyer loss","A protection buyer holds GBP 9,000,000 notional. The spread narrows from 420 bp to 300 bp and duration is 3.8 years. Calculate the buyer's approximate profit or loss, retaining the sign.","buyer_pnl",{"starting_spread_bp":420,"ending_spread_bp":300,"duration":3.8,"notional":9_000_000},2,"GBP",edge=True)
add("notional-from-profit",4,C,"Recover CDS notional","A protection buyer earns USD 315,000 when the spread widens from 150 bp to 220 bp. Current CDS duration is 4.5 years. Calculate the CDS notional.","notional_from_pnl",{"pnl":315_000,"starting_spread_bp":150,"ending_spread_bp":220,"duration":4.5},2,"USD")
add("duration-from-profit",4,C,"Recover CDS duration","A protection seller earns EUR 168,000 on EUR 8,000,000 notional when the spread narrows from 220 bp to 160 bp. Calculate the CDS duration used in the approximation.","duration_from_abs_pnl",{"pnl":168_000,"starting_spread_bp":220,"ending_spread_bp":160,"notional":8_000_000},2,"years")
add("ending-spread-from-pnl",4,C,"Recover ending spread","A protection buyer holds CAD 12,000,000 notional with duration of 3.2 years. Starting spread is 275 bp and the position gains CAD 230,400. Calculate the ending spread.","ending_spread_from_pnl",{"pnl":230_400,"starting_spread_bp":275,"duration":3.2,"notional":12_000_000},1,"bp")
add("long-short-credit-pnl",4,C,"Long/short CDS profit","An investor buys USD 5,000,000 protection on Company A, whose spread rises from 180 bp to 250 bp with duration 4.0, and sells USD 5,000,000 protection on Company B, whose spread falls from 220 bp to 190 bp with duration 3.5. Calculate the combined approximate profit.","long_short_pnl",{"buy_start":180,"buy_end":250,"buy_duration":4,"buy_notional":5_000_000,"sell_start":220,"sell_end":190,"sell_duration":3.5,"sell_notional":5_000_000},2,"USD")
add("two-leg-relative-value-pnl",4,V,"Unequal-notional relative-value trade","An investor buys EUR 7,500,000 protection on Issuer X at 260 bp with duration 4.2 and sells EUR 10,000,000 protection on Issuer Y at 180 bp with duration 3.1. At unwind, X is at 330 bp and Y is at 145 bp. Calculate the combined approximate profit.","long_short_pnl",{"buy_start":260,"buy_end":330,"buy_duration":4.2,"buy_notional":7_500_000,"sell_start":180,"sell_end":145,"sell_duration":3.1,"sell_notional":10_000_000},2,"EUR",layout="full")
add("bond-cds-residual",4,V,"Residual credit-spread hedge result","An investor owns USD 20,000,000 of a bond with credit-spread duration 4.8 and buys matching-notional CDS protection with duration 4.2. The issuer's credit spread widens from 200 bp to 325 bp. Using the duration approximations for both positions and ignoring interest-rate changes, calculate the combined bond-plus-CDS profit or loss, retaining the sign.","hedged_residual_pnl",{"starting_spread_bp":200,"ending_spread_bp":325,"cds_duration":4.2,"bond_duration":4.8,"notional":20_000_000},2,"USD",layout="full")

# Block 6: curve, basis, and relative-value applications.
add("bond-spread-over-reference",5,E,"Bond credit spread","A corporate bond yields 6.40% and the market reference rate is 2.90%. Calculate the bond's credit spread.","bond_credit_spread",{"bond_yield":.064,"reference_rate":.029},1,"bp")
add("cds-bond-basis",5,E,"CDS-bond basis","A corporate bond yields 7.00%, the market reference rate is 2.50%, and comparable CDS protection trades at 425 bp. Define basis as CDS spread minus bond credit spread. Calculate the basis.","basis_bp",{"bond_yield":.07,"reference_rate":.025,"cds_spread_bp":425},1,"bp")
add("credit-curve-slope",5,E,"Credit-curve slope","A company's two-year CDS spread is 160 bp and its seven-year CDS spread is 285 bp. Calculate the long-maturity spread minus the short-maturity spread.","curve_slope",{"short_spread_bp":160,"long_spread_bp":285},1,"bp")
add("basis-convergence-return",5,C,"Basis-trade convergence return","A bond yields 6.20%, the market reference rate is 2.40%, and comparable CDS protection costs 350 bp. If the bond and CDS credit spreads converge, calculate the gross spread return captured by buying the bond and buying protection.","basis_profit_pct",{"bond_yield":.062,"reference_rate":.024,"cds_spread_bp":350},2,"%")
add("basis-convergence-dollar",5,C,"Dollar basis-trade profit","A bond yields 7.80%, the market reference rate is 3.10%, and comparable CDS protection costs 430 bp. On USD 15,000,000 notional, calculate the gross dollar profit if the 40 bp disparity converges fully, ignoring transaction and financing changes.","basis_profit_dollar",{"bond_yield":.078,"reference_rate":.031,"cds_spread_bp":430,"notional":15_000_000},2,"USD")
add("relative-spread-widening",5,C,"Long/short spread differential","Immediately after a sector shock, Company A's spread is 340 bp and Company B's is 230 bp. At unwind, A is 315 bp and B is 165 bp. Calculate the change in A spread minus B spread from initiation to unwind.","relative_spread_change",{"a_start":340,"b_start":230,"a_end":315,"b_end":165},1,"bp")
add("curve-steepening",5,C,"Credit-curve steepening","A company's two-year and ten-year CDS spreads begin at 140 bp and 290 bp. Later they are 155 bp and 360 bp. Calculate the increase in the long-minus-short credit-curve slope.","curve_slope_change",{"short_start":140,"long_start":290,"short_end":155,"long_end":360},1,"bp")
add("curve-trade-pnl",5,C,"Duration-weighted curve-trade profit","An investor buys USD 8,000,000 long-maturity protection with duration 6.0 and sells USD 8,000,000 short-maturity protection with duration 2.0. The long spread widens from 300 bp to 380 bp, while the short spread widens from 150 bp to 170 bp. Calculate the combined approximate profit.","long_short_pnl",{"buy_start":300,"buy_end":380,"buy_duration":6,"buy_notional":8_000_000,"sell_start":150,"sell_end":170,"sell_duration":2,"sell_notional":8_000_000},2,"USD")
add("duration-balanced-curve",5,V,"Duration-balanced curve hedge","An investor buys EUR 12,000,000 of long-maturity CDS protection with duration 7.5 and wants to sell short-maturity protection with duration 2.5 so that a parallel one-basis-point spread shift has zero first-order effect. Calculate the required short-maturity CDS notional.","duration_balanced_notional",{"long_notional":12_000_000,"long_duration":7.5,"short_duration":2.5},2,"EUR",layout="full")
add("index-components-convergence",5,V,"Index-versus-components convergence","The aggregate cost of single-name protection on an index portfolio is 145 bp while equivalent index protection costs 132 bp. A convergence trade has USD 50,000,000 notional and total round-trip transaction costs of 4 bp. Assuming full convergence, calculate net profit after transaction costs.","index_component_convergence",{"component_cost_bp":145,"index_cost_bp":132,"costs_bp":4,"notional":50_000_000},2,"USD",layout="full")


CONCEPTS = [
    (E,"CDS counterparties",REFS[0],"Which party is short the single-name reference entity's credit?",["The protection buyer","The protection seller","The reference entity"],"The protection buyer benefits when the reference entity's credit quality deteriorates."),
    (E,"Reference entity",REFS[0],"In a single-name CDS, the borrower whose credit quality underlies the contract is the:",["reference entity.","protection seller.","determinations committee."],"The reference entity is the third-party borrower whose credit risk is transferred."),
    (E,"Standard coupons",REFS[0],"Which coupon convention is most typical?",["1% for investment grade and 5% for high yield","5% for investment grade and 1% for high yield","A unique coupon equal to every current market spread"],"Standardized CDS coupons are commonly 1% for investment grade and 5% for high yield."),
    (E,"Credit events",REFS[0],"Which event is commonly recognized as a CDS credit event?",["Failure to pay after the contractual grace period","A routine ratings outlook change","A voluntary early bond redemption"],"Bankruptcy, failure to pay, and qualifying restructuring are the principal covered events."),
    (E,"Cash settlement",REFS[0],"A cash-settled CDS payment is based primarily on:",["notional multiplied by loss given default established through the auction recovery rate.","the protection buyer's original bond purchase price.","the reference entity's equity market capitalization."],"Cash settlement pays notional times one minus the auction recovery rate."),
    (E,"Index construction",REFS[1],"Standard CDX and iTraxx CDS indexes are generally:",["equally weighted.","market-capitalization weighted.","weighted by each issuer's recovery rate."],"The module states that CDS indexes are equally weighted."),
    (E,"Hazard rate",REFS[2],"A hazard rate is the probability of default:",["conditional on no earlier default.","without regard to survival in prior periods.","after recovery has already occurred."],"Hazard rates are conditional default probabilities."),
    (E,"Credit curve",REFS[2],"An upward-sloping credit curve generally indicates:",["greater implied default likelihood in later years.","certain default in the first year.","identical present values at every maturity."],"Higher longer-term spreads generally reflect greater later-period credit risk."),
    (E,"Basis definition",REFS[5],"A negative basis exists when:",["the bond credit spread exceeds the CDS spread.","the CDS spread exceeds the bond credit spread.","the bond yield equals the market reference rate."],"The module calls the basis negative when credit compensation is higher in the bond market."),
    (E,"Types of CDS",REFS[0],"Which CDS type covers losses on a portfolio only within prespecified attachment and detachment levels?",["Tranche CDS","Single-name CDS","A plain CDS index without tranching"],"A tranche CDS covers only a specified layer of portfolio losses; detailed tranche valuation is beyond the module's scope."),
    (E,"Standard maturity dates",REFS[0],"Standard CDS maturity dates generally fall on the 20th day of:",["March, June, September, or December.","January, April, July, or October.","every calendar month without convention."],"Standard maturities use quarterly twentieth-day dates, with March and September especially liquid."),
    (E,"Index quotation convention",REFS[1],"Which quotation pairing is most typical for CDS indexes?",["Investment-grade indexes in spreads; high-yield indexes in prices","Investment-grade indexes in prices; high-yield indexes only in recovery rates","Both types quoted only as bond yields"],"The module distinguishes spread quotation for investment-grade indexes from price quotation for high-yield indexes."),
    (C,"Reference obligation coverage",REFS[0],"A CDS with a senior unsecured reference obligation generally covers deliverable debt that is:",["equal or higher in seniority.","strictly subordinated only.","limited to the exact maturity of the reference bond."],"Coverage normally extends to obligations with equal or higher priority."),
    (C,"Cheapest to deliver",REFS[0],"After a credit event, the cheapest-to-deliver obligation is:",["the lowest-priced eligible obligation of the required seniority.","the lowest-priced debt regardless of seniority.","always the exact reference obligation."],"Eligibility and seniority are checked before selecting the lowest-priced deliverable debt."),
    (C,"Index terminology",REFS[1],"Which statement reflects the module's terminology warning?",["Buying a CDX is long credit exposure, unlike buying protection in single-name CDS.","Buying a CDX and buying single-name protection are both short credit exposure.","Selling a CDX has no credit exposure."],"The module highlights the opposite buy/sell terminology used for index positions."),
    (C,"ISDA master agreement",REFS[0],"Before transacting standardized CDS with a counterparty, parties generally:",["sign an ISDA master agreement.","purchase the reference obligation.","wait for a credit event."],"The ISDA master agreement specifies governing terms before transactions occur."),
    (C,"Determinations Committee",REFS[0],"The ISDA Determinations Committee is responsible for determining:",["whether a credit or succession event occurred.","the reference entity's equity valuation.","each dealer's desired CDS inventory."],"The committee rules on credit and succession events under ISDA protocols."),
    (C,"Restructuring",REFS[0],"A qualifying restructuring credit event is generally:",["involuntary or coercive and jurisdiction-dependent.","any voluntary refinancing.","universally excluded outside the United States."],"The module distinguishes qualifying coercive or involuntary restructurings and jurisdictional treatment."),
    (C,"Settlement choice",REFS[0],"An investor holding a bond worth more than the auction cheapest-to-deliver price generally prefers:",["cash settlement, retaining and selling the more valuable bond.","physical settlement of that same more valuable bond.","to forgo the CDS payment."],"Cash settlement preserves the extra value of the investor's higher-priced bond."),
    (C,"Index roll",REFS[1],"Moving from an older CDS index series into the latest series is called:",["a roll.","a succession event.","physical settlement."],"The newest series is on-the-run, and moving into it is a roll."),
    (C,"Defaulted index name",REFS[1],"When an index constituent defaults, it is generally:",["removed and settled as a single-name CDS according to its index weight.","left permanently in the index at full notional.","replaced without any settlement."],"The defaulted name is settled and the index continues with reduced notional."),
    (C,"Protection and premium legs",REFS[2],"At initiation, a positive PV(protection leg) minus PV(premium leg) means:",["the protection buyer pays an upfront amount to the seller.","the seller pays an upfront amount to the buyer.","the CDS must be cancelled."],"The party receiving the more valuable leg compensates the other through the upfront payment."),
    (C,"Constant hazard curve",REFS[2],"Even with a constant hazard rate, the credit curve need not be perfectly flat because of:",["discounting.","equal index weights.","physical settlement."],"Different present values across maturities can prevent a perfectly flat curve."),
    (C,"Monetizing a gain",REFS[4],"A protection buyer monetizes an accumulated CDS gain most directly by:",["entering an offsetting contract as protection seller with matching remaining terms.","buying additional protection with a different maturity.","waiting for the reference entity to issue equity."],"An offsetting CDS realizes the market value of the original position."),
    (C,"Credit exposure management",REFS[5],"A bondholder wanting temporary credit-risk reduction without selling an illiquid bond can:",["buy CDS protection.","sell CDS protection.","buy the issuer's equity."],"Buying protection transfers credit exposure while the bond remains owned."),
    (C,"Long-short credit trade",REFS[5],"If Issuer A's credit quality is expected to improve relative to Issuer B's, an appropriate trade is to:",["sell protection on A and buy protection on B.","buy protection on A and sell protection on B.","sell protection on both issuers."],"Selling protection is long A's credit; buying protection is short B's credit."),
    (C,"Curve-flattening hedge",REFS[5],"Concern about near-term default but not long-term default is most consistent with:",["buying short-maturity protection and selling long-maturity protection.","selling short-maturity protection and buying long-maturity protection.","selling protection at both maturities."],"A bearish flattening view expects short spreads to rise relative to long spreads."),
    (C,"Credit-event vote",REFS[0],"An ISDA regional Determinations Committee declares a credit event with:",["a 12-of-15 supermajority.","a simple vote of any 8 members.","unanimous consent of all protection sellers."],"The committee has 15 members and requires 12 votes to declare a credit event."),
    (C,"Succession event",REFS[0],"If a corporate reorganization makes responsibility for debt unclear, a declared succession event can:",["modify or split the CDS among successor obligors.","automatically cancel all CDS without payment.","convert every CDS into equity."],"The Determinations Committee interprets the successor obligation and may allocate the contract among entities."),
    (C,"Physical settlement",REFS[0],"Under physical settlement, the protection buyer generally:",["delivers eligible debt and receives the CDS notional.","retains all debt and receives only LGD in cash.","delivers equity and receives the auction recovery amount."],"Physical settlement exchanges deliverable debt for the notional amount."),
    (C,"Credit correlation",REFS[0],"Holding other inputs equal, greater default correlation within a protected portfolio generally makes protection:",["more costly.","less costly because diversification rises.","unaffected because index names are equally weighted."],"Higher connectedness of defaults reduces diversification and raises protection cost."),
    (C,"Central clearing",REFS[1],"Central clearing supports CDS markets primarily by:",["collecting/distributing payments, imposing margin, and marking positions to market.","eliminating every reference-entity default.","replacing the ISDA definitions with exchange listing rules."],"Clearinghouses manage collateral and payment mechanics while facilitating offsetting transactions."),
    (V,"Counterparty risk",REFS[0],"Buying CDS protection does not eliminate all credit risk because the buyer also faces:",["the risk that the protection seller cannot perform.","no exposure once premiums begin.","only the reference entity's equity volatility."],"The protection promise itself creates counterparty credit exposure."),
    (V,"Actual versus auction recovery",REFS[0],"A protection buyer who also owns the debt must accept that:",["auction recovery can differ from ultimate realized recovery on the debt.","auction recovery is guaranteed to equal final liquidation proceeds.","cash settlement ignores the cheapest-to-deliver obligation."],"The auction supplies a timely settlement recovery estimate, not the final realized recovery."),
    (V,"Naked sovereign CDS",REFS[5],"According to the module, naked CDS positions are:",["generally permitted, but naked sovereign CDS are banned in Europe.","universally prohibited in every market.","permitted only when the protection buyer owns the bond."],"The source notes the specific European restriction on naked sovereign CDS."),
    (V,"Parallel curve shift",REFS[5],"For an expected parallel widening in spreads, longer-maturity CDS protection generally has:",["greater value sensitivity than shorter-maturity protection.","lower value sensitivity regardless of duration.","zero sensitivity because only curve shape matters."],"Longer-duration CDS generally respond more to a common spread shift."),
    (V,"Leveraged-buyout trade",REFS[5],"Anticipating a debt-financed leveraged buyout, a cross-market trade consistent with the module is:",["buy the target's equity and buy CDS protection on the increasingly leveraged issuer.","short the target's equity and sell protection on the issuer.","buy the target's equity and sell protection on the issuer."],"The equity can rise on the bid while added leverage can widen CDS spreads."),
    (V,"Index-component arbitrage",REFS[5],"An index-versus-components trade depends critically on:",["convergence after accounting for potentially significant transaction costs.","the impossibility of spread differences.","physical delivery of every index constituent."],"The source cautions that costs can eliminate the apparent convergence profit."),
    (V,"Premium termination",REFS[0],"After a covered credit event occurs and the CDS is settled, the protection buyer's periodic premiums:",["terminate rather than continuing to contractual maturity.","continue unchanged through maturity.","are converted into bond coupons."],"The payment series ends when the credit event triggers settlement."),
    (V,"Convergence at expiry",REFS[4],"If no credit event occurs and a CDS approaches expiration, its spread should generally:",["converge toward zero as the remaining default window disappears.","converge toward the standardized coupon regardless of risk.","rise without bound because recovery becomes irrelevant."],"With no default and almost no protection period remaining, the CDS spread approaches zero."),
]


def concept_html(spec: dict[str, Any]) -> str:
    sheets: list[str] = []
    for page, start in enumerate(range(0, len(spec["questions"]), 2), 1):
        cards = []
        for q in spec["questions"][start:start+2]:
            opts = "".join(f"<li><span>{chr(65+i)}.</span> {html.escape(o)}</li>" for i,o in enumerate(q["options"]))
            cards.append(f'<article class="card"><div class="meta"><b>Question {q["id"]}</b><span>{html.escape(q["difficulty"])}</span></div><h2>{html.escape(q["title"])}</h2><p>{html.escape(q["stem"])}</p><ol>{opts}</ol><div class="answer-line">Answer: ________</div></article>')
        sheets.append(f'<section class="sheet"><header>Fixed Income LM5 · Concept Companion</header><main>{"".join(cards)}</main><footer>Question page {page}</footer></section>')
    rows = [f'<tr><td>{q["id"]}</td><td>{chr(65+q["answer_index"])}</td><td>{html.escape(q["rationale"])}</td></tr>' for q in spec["questions"]]
    for i in range(0,len(rows),10):
        sheets.append(f'<section class="sheet key"><header>Fixed Income LM5 · Answer Key</header><h1>Concept Companion Answer Key</h1><table><thead><tr><th>Q</th><th>Answer</th><th>Rationale</th></tr></thead><tbody>{"".join(rows[i:i+10])}</tbody></table><footer>Answer key {i//10+1}</footer></section>')
    css="""@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd;color:#111;font-family:'Times New Roman',serif}.sheet{width:210mm;height:297mm;margin:0 auto 8mm;background:#fff;padding:13mm 15mm 12mm;display:flex;flex-direction:column;page-break-after:always;overflow:hidden}.sheet header{border-bottom:1px solid #111;padding-bottom:3mm;font:700 9pt Arial,sans-serif;text-transform:uppercase;letter-spacing:.08em}.sheet footer{margin-top:auto;border-top:1px solid #777;padding-top:2mm;text-align:right;font:8pt Arial,sans-serif}.sheet main{display:grid;grid-template-rows:1fr 1fr;gap:7mm;flex:1;padding-top:7mm}.card{border:1.2px solid #111;padding:7mm;break-inside:avoid}.meta{display:flex;justify-content:space-between;font:8.5pt Arial,sans-serif;text-transform:uppercase}.card h2{font-size:14pt;margin:4mm 0 3mm}.card p{font-size:11pt;line-height:1.38;margin:0 0 4mm}.card ol{list-style:none;padding:0;margin:0}.card li{font-size:10.5pt;line-height:1.32;margin:2.6mm 0;padding-left:7mm;text-indent:-7mm}.card li span{font-weight:bold}.answer-line{margin-top:6mm;border-top:1px solid #aaa;padding-top:4mm;font:10pt Arial,sans-serif}.key h1{font-size:20pt;margin:8mm 0}.key table{border-collapse:collapse;width:100%;font-size:10pt;line-height:1.3}.key th,.key td{border:1px solid #777;padding:3mm;vertical-align:top}.key th{background:#eee;font-family:Arial,sans-serif}.key td:first-child,.key td:nth-child(2){text-align:center;width:12mm;font-weight:bold}@media print{body{background:#fff}.sheet{margin:0}}"""
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(spec["title"])}</title><style>{css}</style></head><body>{"".join(sheets)}</body></html>'


def validate() -> None:
    assert len(questions)==60
    assert Counter(q["difficulty"] for q in questions)=={E:18,C:30,V:12}
    by_block: defaultdict[str,Counter[str]]=defaultdict(Counter)
    for q in questions: by_block[q["module"]][q["difficulty"]]+=1
    assert all(by_block[b]=={E:3,C:5,V:2} for b in BLOCKS),by_block
    assert len(CONCEPTS)==40
    assert Counter(q[0] for q in CONCEPTS)=={E:12,C:20,V:8}


def main() -> None:
    validate()
    ordered=[q for d in DIFFICULTIES for q in questions if q["difficulty"]==d]
    for i,q in enumerate(ordered,1): q["id"]=i
    numerical={
        "title":"Fixed Income LM5 - Credit Default Swaps Numerical Workbook",
        "subtitle":"Original numerical practice | Credit Default Swaps",
        "disclaimer":"Not official CFA Institute material. Questions are original and numerically validated.",
        "source":{"file":SOURCE,"module":"Learning Module 5: Credit Default Swaps, printed pp. 275-308, PDF pp. 283-316"},
        "submodules":list(BLOCKS),
        "coverage":[{"id":q["code"],"topic":q["title"],"source_ref":q["source_ref"],"edge":q["audit"]["edge"]} for q in ordered],
        "questions":ordered,
    }
    concept=[]
    for i,(difficulty,title,ref,stem,options,rationale) in enumerate(CONCEPTS,1):
        target=(i-1)%3
        balanced=options[1:]
        balanced.insert(target,options[0])
        concept.append({"id":i,"difficulty":difficulty,"title":title,"source_ref":ref,"stem":stem,"options":balanced,"answer_index":target,"rationale":rationale})
    conceptual={"title":"Fixed Income LM5 - Credit Default Swaps Concept Companion","subtitle":"Original conceptual practice | Credit Default Swaps","disclaimer":"Not official CFA Institute material. Questions are original and source-locked.","source":numerical["source"],"questions":concept}
    NUM_JSON.write_text(json.dumps(numerical,indent=2,ensure_ascii=False)+"\n")
    CONCEPT_JSON.write_text(json.dumps(conceptual,indent=2,ensure_ascii=False)+"\n")
    CONCEPT_HTML.write_text(concept_html(conceptual))
    rows=["# Credit Default Swaps - Source Audit","",f"- Sole authority: `{SOURCE}`","- Boundary: Learning Module 5, printed pp. 275-308, PDF pp. 283-316","- Extraction: page-aware `pdftotext -layout`; teaching text, exhibits, examples, summary, practice problems, and solutions reviewed","- Numerical workbook: 60 questions; 18 Easy, 30 CFA-style exam level, 12 Very difficult","- Concept companion: 40 questions; 12 Easy, 20 CFA-style exam level, 8 Very difficult","","## Learning outcome statement trace","","| LOS | Required capability | Coverage |","|---|---|---|","| 1 | Describe CDS, single-name/index CDS, and product parameters | Numerical Blocks 1-2; C1-C3, C6, C10-C16, C20-C21 |","| 2 | Describe credit events and settlement protocols | Numerical Block 1; C4-C5, C14, C16-C19, C28-C30, C33-C34, C39 |","| 3 | Explain principles and factors influencing CDS pricing | Numerical Blocks 3-5; C7-C8, C22-C24, C31-C32, C40 |","| 4 | Manage credit exposure and express credit-curve level/shape views | Numerical Blocks 2, 5-6; C15, C20-C21, C24-C27, C32, C36 |","| 5 | Exploit valuation disparities across bonds, loans, equities, and equity-linked instruments | Numerical Block 6; C9, C25-C27, C35, C37-C38 |","","## Numerical block allocation","","| Block | Scope | Allocation | Source |","|---|---|---|---|" ]
    for b,ref in zip(BLOCKS,REFS): rows.append(f"| {b} | Ten original scalar applications | 3 Easy / 5 CFA / 2 Very difficult | {ref} |")
    rows += ["","## Numerical coverage ledger","","| Q | Coverage ID | Block | Difficulty | Source | Edge |","|---|---|---|---|---|---|"]
    for q in ordered: rows.append(f'| {q["id"]} | {q["code"]} | {q["module"]} | {q["difficulty"]} | {q["source_ref"]} | {"Yes" if q["audit"]["edge"] else "No"} |')
    rows += ["","## Conceptual coverage ledger","","| C | Topic | Difficulty | Source |","|---|---|---|---|"]
    for q in concept: rows.append(f'| C{q["id"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} |')
    rows += ["","## Scope and solvability decisions","","- Qualitative definitions, institutional conventions, trade direction, and legal/settlement boundaries are tested in the concept companion rather than encoded as arbitrary numbers.","- Multi-period pricing questions use explicitly stated discrete year-end default and payment timing; no continuous-time model is imported.","- All reverse questions are closed form. No calibration, root-finding, iteration, optimization, simulation, or trial-and-guess is required.","- Tranche valuation, CDS swaptions, and specialist correlation modeling are excluded because the source explicitly places them beyond scope.","- The apparent source typo in the naked-CDS paragraph about the direction of the speculative view is not reproduced; the workbook follows the module's repeated buyer-short/seller-long framework.","- Questions are original and do not reproduce official examples or end-of-module questions.",""]
    AUDIT.write_text("\n".join(rows))
    for p in (NUM_JSON,CONCEPT_JSON,CONCEPT_HTML,AUDIT): print(f"wrote {p}")


if __name__=="__main__": main()
