#!/usr/bin/env python3
"""Independently verify the Credit Default Swaps workbooks."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


HERE=Path(__file__).resolve().parent
NUM=HERE/"Credit Default Swaps - Numerical Workbook.json"
CONCEPT=HERE/"Credit Default Swaps - Concept Companion.json"
NUM_HTML=HERE/"Credit Default Swaps - Numerical Workbook.html"
CONCEPT_HTML=HERE/"Credit Default Swaps - Concept Companion.html"
MIX60={"Easy":18,"CFA-style exam level":30,"Very difficult":12}
MIX40={"Easy":12,"CFA-style exam level":20,"Very difficult":8}
BLOCK_MIX={"Easy":3,"CFA-style exam level":5,"Very difficult":2}


def compute(kind: str, a: dict[str,Any]) -> float:
    if kind=="annual_coupon": return a["notional"]*a["coupon"]
    if kind=="lgd_pct": return 100*(1-a["recovery"])
    if kind=="payout": return a["notional"]*(1-a["recovery"])
    if kind=="ctd_recovery": return 100*min(a["eligible_prices"])
    if kind=="cash_total": return a["notional"]*(1-a["ctd_recovery"])+a["bond_face"]*a["bond_price"]
    if kind=="cash_advantage": return a["notional"]*(1-a["ctd_recovery"])+a["bond_face"]*a["bond_price"]-a["notional"]
    if kind=="combined_recovery": return a["bond_face"]*a["bond_price"]+a["cds_notional"]*(1-a["auction_recovery"])
    if kind=="net_credit_loss": return a["bond_face"]*(1-a["bond_recovery"])-a["cds_notional"]*(1-a["auction_recovery"])
    if kind=="coupon_until_event": return a["notional"]*a["coupon"]*a["months"]/12
    if kind=="index_weight": return 100/a["names"]
    if kind=="index_name_notional": return a["index_notional"]/a["names"]
    if kind=="remaining_index_notional": return a["index_notional"]*(a["names"]-a["defaults"])/a["names"]
    if kind=="net_name_exposure": return a["index_notional"]/a["names"]-a["single_name_hedge"]
    if kind=="hedged_pct": return a["single_name_hedge"]*a["names"]/a["index_notional"]*100
    if kind=="index_default_payout": return a["index_notional"]/a["names"]*(1-a["recovery"])
    if kind=="remaining_coupon": return a["index_notional"]*(a["names"]-a["defaults"])/a["names"]*a["coupon"]
    if kind=="multi_index_payout": return math.fsum(a["index_notional"]/a["names"]*(1-r) for r in a["recoveries"])
    if kind=="net_index_loss":
        gross=math.fsum(a["index_notional"]/a["names"]*(1-r) for r in a["recoveries"])
        received=math.fsum(n*(1-r) for n,r in zip(a["hedges"],a["recoveries"]))
        return gross-received
    if kind=="spread_from_pd": return a["pd"]*(1-a["recovery"])*10000
    if kind=="survival_one": return (1-a["hazard"])*100
    if kind=="expected_loss": return a["exposure"]*a["pd"]*(1-a["recovery"])
    if kind=="survival_multi": return math.prod(1-h for h in a["hazards"])*100
    if kind=="default_multi": return (1-math.prod(1-h for h in a["hazards"]))*100
    if kind=="unconditional_year_default": return math.prod(1-h for h in a["prior_hazards"])*a["hazard"]*100
    if kind=="discounted_el": return a["exposure"]*a["pd"]*(1-a["recovery"])*(1+a["risk_free"])**(-a["time"])
    if kind=="cva_sum":
        values=[]; survival=1.0
        for t,hazard in enumerate(a["hazards"],1):
            values.append(a["exposure"]*survival*hazard*(1-a["recovery"])*(1+a["risk_free"])**(-t))
            survival*=1-hazard
        return math.fsum(values)
    if kind=="risky_upfront":
        survival=1.0; protection=[]; premium=[]
        for t,hazard in enumerate(a["hazards"],1):
            df=(1+a["risk_free"])**(-t)
            protection.append(a["notional"]*survival*hazard*(1-a["recovery"])*df)
            survival*=1-hazard
            premium.append(a["notional"]*a["coupon"]*survival*df)
        return math.fsum(protection)-math.fsum(premium)
    if kind=="upfront_pct": return (a["spread_bp"]-a["coupon_bp"])*a["duration"]/100
    if kind=="cds_price": return 100-(a["spread_bp"]-a["coupon_bp"])*a["duration"]/100
    if kind=="spread_from_upfront": return a["coupon_bp"]+100*a["upfront_pct"]/a["duration"]
    if kind=="dollar_upfront": return (a["spread_bp"]-a["coupon_bp"])*a["duration"]/10000*a["notional"]
    if kind=="duration_from_upfront": return 100*a["upfront_pct"]/(a["spread_bp"]-a["coupon_bp"])
    if kind=="coupon_from_price": return a["spread_bp"]-100*(100-a["price"])/a["duration"]
    if kind=="pd_from_spread": return a["spread_bp"]/100/(1-a["recovery"])
    if kind=="pd_from_price":
        spread=a["coupon_bp"]+100*(100-a["price"])/a["duration"]
        return spread/100/(1-a["recovery"])
    if kind=="recovery_from_price":
        spread=a["coupon_bp"]+100*(100-a["price"])/a["duration"]
        return (1-spread/10000/a["pd"])*100
    if kind=="buyer_pnl": return (a["ending_spread_bp"]-a["starting_spread_bp"])*a["duration"]*a["notional"]/10000
    if kind=="seller_pnl": return (a["starting_spread_bp"]-a["ending_spread_bp"])*a["duration"]*a["notional"]/10000
    if kind=="price_change_pct": return (a["ending_spread_bp"]-a["starting_spread_bp"])*a["duration"]/100
    if kind=="notional_from_pnl": return a["pnl"]*10000/((a["ending_spread_bp"]-a["starting_spread_bp"])*a["duration"])
    if kind=="duration_from_pnl": return a["pnl"]*10000/((a["ending_spread_bp"]-a["starting_spread_bp"])*a["notional"])
    if kind=="duration_from_abs_pnl": return a["pnl"]*10000/(abs(a["ending_spread_bp"]-a["starting_spread_bp"])*a["notional"])
    if kind=="ending_spread_from_pnl": return a["starting_spread_bp"]+a["pnl"]*10000/(a["duration"]*a["notional"])
    if kind=="long_short_pnl":
        bought=(a["buy_end"]-a["buy_start"])*a["buy_duration"]*a["buy_notional"]/10000
        sold=(a["sell_start"]-a["sell_end"])*a["sell_duration"]*a["sell_notional"]/10000
        return bought+sold
    if kind=="hedged_residual_pnl": return (a["ending_spread_bp"]-a["starting_spread_bp"])*(a["cds_duration"]-a["bond_duration"])*a["notional"]/10000
    if kind=="bond_credit_spread": return (a["bond_yield"]-a["reference_rate"])*10000
    if kind=="basis_bp": return a["cds_spread_bp"]-(a["bond_yield"]-a["reference_rate"])*10000
    if kind=="relative_spread_change": return a["a_end"]-a["b_end"]-a["a_start"]+a["b_start"]
    if kind=="basis_profit_pct": return ((a["bond_yield"]-a["reference_rate"])*10000-a["cds_spread_bp"])/100
    if kind=="basis_profit_dollar": return ((a["bond_yield"]-a["reference_rate"])*10000-a["cds_spread_bp"])/10000*a["notional"]
    if kind=="curve_slope": return a["long_spread_bp"]-a["short_spread_bp"]
    if kind=="curve_slope_change": return a["long_end"]-a["short_end"]-a["long_start"]+a["short_start"]
    if kind=="duration_balanced_notional": return a["long_notional"]*a["long_duration"]/a["short_duration"]
    if kind=="index_component_convergence": return (a["component_cost_bp"]-a["index_cost_bp"]-a["costs_bp"])*a["notional"]/10000
    raise AssertionError(kind)


def rounded(value: float, places: int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)


def reconstruct(kind: str, a: dict[str,Any], result: float) -> bool:
    if kind=="cash_advantage":
        return abs(result+a["notional"]-(a["notional"]*(1-a["ctd_recovery"])+a["bond_face"]*a["bond_price"]))<1e-7
    if kind=="net_credit_loss":
        return abs(result+a["cds_notional"]*(1-a["auction_recovery"])-a["bond_face"]*(1-a["bond_recovery"]))<1e-7
    if kind=="multi_index_payout":
        unit=a["index_notional"]/a["names"]
        return abs(result/unit-math.fsum(1-r for r in a["recoveries"]))<1e-10
    if kind=="net_index_loss":
        gross=math.fsum(a["index_notional"]/a["names"]*(1-r) for r in a["recoveries"])
        hedge=math.fsum(n*(1-r) for n,r in zip(a["hedges"],a["recoveries"]))
        return abs(result+hedge-gross)<1e-7
    if kind=="cva_sum":
        survival=[1.0]
        for h in a["hazards"][:-1]: survival.append(survival[-1]*(1-h))
        alternate=a["exposure"]*(1-a["recovery"])*math.fsum(s*h/(1+a["risk_free"])**t for t,(s,h) in enumerate(zip(survival,a["hazards"]),1))
        return abs(result-alternate)<1e-7
    if kind=="risky_upfront":
        survival=1.0; protection=0.0; premium=0.0
        for t,h in enumerate(a["hazards"],1):
            protection+=a["notional"]*survival*h*(1-a["recovery"])/(1+a["risk_free"])**t
            survival*=1-h
            premium+=a["notional"]*a["coupon"]*survival/(1+a["risk_free"])**t
        return abs(result+premium-protection)<1e-7
    if kind=="duration_from_upfront": return abs((a["spread_bp"]-a["coupon_bp"])*result/100-a["upfront_pct"])<1e-10
    if kind=="coupon_from_price": return abs(100-(a["spread_bp"]-result)*a["duration"]/100-a["price"])<1e-10
    if kind=="pd_from_price":
        spread=result/100*(1-a["recovery"])*10000
        price=100-(spread-a["coupon_bp"])*a["duration"]/100
        return abs(price-a["price"])<1e-9
    if kind=="recovery_from_price":
        spread=a["pd"]*(1-result/100)*10000
        price=100-(spread-a["coupon_bp"])*a["duration"]/100
        return abs(price-a["price"])<1e-9
    if kind=="notional_from_pnl":
        pnl=(a["ending_spread_bp"]-a["starting_spread_bp"])/10000*a["duration"]*result
        return abs(pnl-a["pnl"])<1e-7
    if kind in {"duration_from_pnl","duration_from_abs_pnl"}:
        delta=abs(a["ending_spread_bp"]-a["starting_spread_bp"]) if kind.endswith("abs_pnl") else a["ending_spread_bp"]-a["starting_spread_bp"]
        return abs(delta/10000*result*a["notional"]-a["pnl"])<1e-7
    if kind=="ending_spread_from_pnl": return abs((result-a["starting_spread_bp"])/10000*a["duration"]*a["notional"]-a["pnl"])<1e-7
    if kind=="duration_balanced_notional": return abs(a["long_notional"]*a["long_duration"]-result*a["short_duration"])<1e-7
    if kind=="long_short_pnl":
        bought=(a["buy_end"]-a["buy_start"])*a["buy_duration"]*a["buy_notional"]/10000
        sold=(a["sell_start"]-a["sell_end"])*a["sell_duration"]*a["sell_notional"]/10000
        return abs(result-bought-sold)<1e-7
    if kind=="hedged_residual_pnl":
        delta=(a["ending_spread_bp"]-a["starting_spread_bp"])/10000*a["notional"]
        return abs(result-delta*(a["cds_duration"]-a["bond_duration"]))<1e-7
    if kind=="index_component_convergence":
        gross=(a["component_cost_bp"]-a["index_cost_bp"])*a["notional"]/10000
        costs=a["costs_bp"]*a["notional"]/10000
        return abs(result+costs-gross)<1e-7
    return math.isfinite(result)


def main() -> None:
    numerical=json.loads(NUM.read_text()); conceptual=json.loads(CONCEPT.read_text())
    qs=numerical["questions"]
    assert len(qs)==60 and [q["id"] for q in qs]==list(range(1,61))
    assert Counter(q["difficulty"] for q in qs)==MIX60
    assert len({q["code"] for q in qs})==60
    assert {r["id"] for r in numerical["coverage"]}=={c for q in qs for c in q["coverage_ids"]}
    by_block: defaultdict[str,Counter[str]]=defaultdict(Counter)
    high_risk={"cash_advantage","net_credit_loss","multi_index_payout","net_index_loss","cva_sum","risky_upfront","duration_from_upfront","coupon_from_price","pd_from_price","recovery_from_price","notional_from_pnl","duration_from_pnl","duration_from_abs_pnl","ending_spread_from_pnl","long_short_pnl","hedged_residual_pnl","duration_balanced_notional","index_component_convergence"}
    checked=0
    for q in qs:
        by_block[q["module"]][q["difficulty"]]+=1
        value=compute(q["audit"]["formula"],q["audit"]["inputs"])
        assert math.isfinite(value),q["id"]
        assert rounded(value,q["answer"]["decimals"])==rounded(q["answer"]["value"],q["answer"]["decimals"]),(q["id"],value,q["answer"]["value"])
        assert re.search(r"calculate",q["stem"],re.I),q["id"]
        assert not re.search(r"trial[- ]and[- ]guess|iterative solution|root[- ]finding|optimization|simulation|calibration",q["stem"],re.I)
        if q["difficulty"]=="Very difficult": assert q["layout"]=="full"
        if q["audit"]["formula"] in high_risk:
            assert reconstruct(q["audit"]["formula"],q["audit"]["inputs"],value),q["id"]
            checked+=1
    assert len(by_block)==6 and all(v==BLOCK_MIX for v in by_block.values()),by_block
    cqs=conceptual["questions"]
    assert len(cqs)==40 and [q["id"] for q in cqs]==list(range(1,41))
    assert Counter(q["difficulty"] for q in cqs)==MIX40
    assert Counter(q["answer_index"] for q in cqs)=={0:14,1:13,2:13}
    for q in cqs:
        assert len(q["options"])==3 and len(set(q["options"]))==3 and q["answer_index"] in (0,1,2)
        assert q["rationale"] and q["source_ref"]
    for p in (NUM_HTML,CONCEPT_HTML):
        text=p.read_text(); assert "http://" not in text and "https://" not in text and "@page" in text and "A4" in text
    assert NUM_HTML.read_text().count('class="question')>=60
    assert CONCEPT_HTML.read_text().count('class="card"')==40
    print(f"PASS: independently verified {len(qs)} numerical answers")
    print(f"PASS: {checked} high-risk secondary/inverse checks")
    print(f"PASS: numerical mix {dict(Counter(q['difficulty'] for q in qs))}")
    print("PASS: all 6 numerical blocks have the exact 3/5/2 allocation")
    print(f"PASS: concept companion mix {dict(Counter(q['difficulty'] for q in cqs))}; answers A/B/C = 14/13/13")
    print("PASS: both HTML files are self-contained A4 documents")


if __name__=="__main__": main()
