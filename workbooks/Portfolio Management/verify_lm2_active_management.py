#!/usr/bin/env python3
"""Independently verify the LM2 numerical and concept workbook artifacts."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

HERE=Path(__file__).resolve().parent
NUM=HERE/"Analysis of Active Portfolio Management - Numerical Workbook.json"
CON=HERE/"Analysis of Active Portfolio Management - Concept Companion.json"
NUM_HTML=HERE/"Analysis of Active Portfolio Management - Numerical Workbook.html"
CON_HTML=HERE/"Analysis of Active Portfolio Management - Concept Companion.html"


def recompute(k: str, x: dict[str,Any]) -> float:
    weighted=lambda w,r: math.fsum(a*b for a,b in zip(w,r))
    if k=="weighted": return weighted(x["weights"],x["returns"])
    if k=="active_diff": return x["portfolio"]-x["benchmark"]
    if k=="active_contrib": return weighted([p-b for p,b in zip(x["pw"],x["bw"])],x["returns"])
    if k=="allocation": return weighted([p-b for p,b in zip(x["pw"],x["bw"])],x["br"])
    if k=="selection": return weighted(x["pw"],[p-b for p,b in zip(x["pr"],x["br"])])
    if k=="total_attr": return weighted(x["pw"],x["pr"])-weighted(x["bw"],x["br"])
    if k=="missing_return": return x["benchmark"]+x["active"]
    if k=="missing_weight": return 100*x["contribution"]/x["active_return"]
    if k=="residual": return x["total"]-math.fsum(x["known"])
    if k=="sharpe": return (x["return"]-x["rf"])/x["risk"]
    if k=="ir": return x["active_return"]/x["active_risk"]
    if k=="ann_mean": return x["period_mean"]*x["periods"]
    if k=="ann_vol": return x["period_vol"]*x["periods"]**.5
    if k=="period_ir": return x["mean"]*x["periods"]/(x["sd"]*x["periods"]**.5)
    if k=="implied_ar": return x["ir"]*x["risk"]
    if k=="implied_risk": return x["active_return"]/x["ir"]
    if k=="difference_ir": return x["ar1"]/x["risk1"]-x["ar2"]/x["risk2"]
    if k=="scaled": return x["weight"]*x["value"]
    if k=="max_sr": return math.hypot(x["srb"],x["ir"])
    if k=="optimal_risk": return x["ir"]*x["sigma_b"]/x["srb"]
    if k=="fund_weight": return 100*x["target_risk"]/x["fund_risk"]
    if k=="bench_weight": return 100*(1-x["target_risk"]/x["fund_risk"])
    if k=="total_risk": return math.hypot(x["sigma_b"],x["sigma_a"])
    if k=="total_return": return x["rf"]+x["sr"]*x["risk"]
    if k=="implied_ir_sr": return (x["srp"]**2-x["srb"]**2)**.5
    if k=="implied_srb": return (x["srp"]**2-x["ir"]**2)**.5
    if k=="constrained_opt_risk": return x["tc"]*x["ir_star"]*x["sigma_b"]/x["srb"]
    if k=="security_active": return x["security"]-x["benchmark"]
    if k=="forecast": return x["ic"]*x["sigma"]*x["score"]
    if k=="weight_ratio": return x["mu1"]*x["sig2"]**2/(x["mu2"]*x["sig1"]**2)
    if k=="active_risk_ind": return math.sqrt(math.fsum((w*s)**2 for w,s in zip(x["weights"],x["sigmas"])))
    if k=="portfolio_active": return weighted(x["weights"],x["mus"])
    if k=="breadth": return x["securities"]*x["periods"]
    if k=="infer_ic_forecast": return x["mu"]/x["sigma"]/x["score"]
    if k=="infer_score": return x["mu"]/x["ic"]/x["sigma"]
    if k=="scale_weights": return x["target"]/x["current"]
    if k=="risk_weighted": return x["mu"]/x["sigma"]
    if k=="basic_ir": return x["ic"]*x["br"]**.5
    if k=="basic_return": return x["ic"]*x["br"]**.5*x["risk"]
    if k=="infer_br": return (x["ir"]/x["ic"])**2
    if k=="infer_ic": return x["ir"]/x["br"]**.5
    if k=="infer_fl_risk": return x["return"]/x["ic"]/x["br"]**.5
    if k=="change_basic_ir": return x["ic"]*(x["new_br"]**.5-x["old_br"]**.5)
    if k=="required_securities": return x["br"]/x["periods"]
    if k=="return_difference": return (x["ic1"]*x["br1"]**.5-x["ic2"]*x["br2"]**.5)*x["risk"]
    if k=="full_ir": return x["tc"]*x["ic"]*x["br"]**.5
    if k=="full_return": return x["tc"]*x["ic"]*x["br"]**.5*x["risk"]
    if k=="infer_tc": return x["ir"]/x["ic"]/x["br"]**.5
    if k=="infer_full_ic": return x["ir"]/x["tc"]/x["br"]**.5
    if k=="infer_full_br": return (x["ir"]/x["tc"]/x["ic"])**2
    if k=="conditional_return": return x["tc"]*x["icr"]*x["br"]**.5*x["risk"]
    if k=="noise": return x["realized"]-x["tc"]*x["icr"]*x["br"]**.5*x["risk"]
    if k=="explained": return 100*x["tc"]*x["tc"]
    if k=="hit_ic": return x["hit_rate"]-(1-x["hit_rate"])
    if k=="infer_hit_rate": return 50*(1+x["ic"])
    if k=="effective_br": return x["n"]/(1+(x["n"]-1)*x["rho"])
    if k=="infer_rho": return (x["n"]-x["br"])/(x["br"]*(x["n"]-1))
    if k=="strategy_risk": return x["sigma_ic"]*x["n"]**.5*x["sigma_rm"]
    if k=="overstatement": return (x["naive_br"]/x["effective_br"])**.5
    raise AssertionError(k)


def rounded(v: float, n: int) -> Decimal:
    return Decimal(str(v)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_UP)


def reconstruct(k: str, x: dict[str,Any], y: float) -> bool:
    if k=="missing_weight": return abs(y/100*x["active_return"]-x["contribution"])<1e-10
    if k=="implied_ir_sr": return abs(y*y+x["srb"]**2-x["srp"]**2)<1e-10
    if k=="implied_srb": return abs(y*y+x["ir"]**2-x["srp"]**2)<1e-10
    if k=="infer_ic_forecast": return abs(y*x["sigma"]*x["score"]-x["mu"])<1e-10
    if k=="infer_score": return abs(x["ic"]*x["sigma"]*y-x["mu"])<1e-10
    if k=="infer_br": return abs(x["ic"]*math.sqrt(y)-x["ir"])<1e-10
    if k=="infer_tc": return abs(y*x["ic"]*math.sqrt(x["br"])-x["ir"])<1e-10
    if k=="infer_full_ic": return abs(x["tc"]*y*math.sqrt(x["br"])-x["ir"])<1e-10
    if k=="infer_full_br": return abs(x["tc"]*x["ic"]*math.sqrt(y)-x["ir"])<1e-10
    if k=="noise": return abs(y+x["tc"]*x["icr"]*math.sqrt(x["br"])*x["risk"]-x["realized"])<1e-10
    if k=="infer_hit_rate": return abs(2*y/100-1-x["ic"])<1e-10
    if k=="infer_rho": return abs(x["n"]/(1+(x["n"]-1)*y)-x["br"])<1e-8
    return math.isfinite(y)


def main() -> None:
    n=json.loads(NUM.read_text()); c=json.loads(CON.read_text()); qs=n["questions"]
    assert len(qs)==80 and [q["id"] for q in qs]==list(range(1,81))
    assert Counter(q["difficulty"] for q in qs)=={"Easy":24,"CFA-style exam level":40,"Very difficult":16}
    assert len({q["code"] for q in qs})==80 and len({q["title"] for q in qs})==80
    assert {r["id"] for r in n["coverage"]}=={z for q in qs for z in q["coverage_ids"]}
    blocks: defaultdict[str,Counter[str]]=defaultdict(Counter); secondary=0
    risky={"missing_weight","implied_ir_sr","implied_srb","infer_ic_forecast","infer_score","infer_br","infer_tc","infer_full_ic","infer_full_br","noise","infer_hit_rate","infer_rho"}
    for q in qs:
        blocks[q["module"]][q["difficulty"]]+=1
        y=recompute(q["audit"]["formula"],q["audit"]["inputs"])
        assert rounded(y,q["answer"]["decimals"])==rounded(q["answer"]["value"],q["answer"]["decimals"]),(q["id"],y,q["answer"])
        assert re.search(r"calculate",q["stem"],re.I) and q["rounding"]
        assert math.isfinite(y)
        if q["audit"]["formula"] in risky:
            assert reconstruct(q["audit"]["formula"],q["audit"]["inputs"],y),q["id"]
            secondary+=1
    assert len(blocks)==8 and all(v=={"Easy":3,"CFA-style exam level":5,"Very difficult":2} for v in blocks.values())
    cq=c["questions"]
    assert len(cq)==40 and Counter(q["difficulty"] for q in cq)=={"Easy":12,"CFA-style exam level":20,"Very difficult":8}
    assert Counter(q["answer_index"] for q in cq)=={0:14,1:13,2:13}
    assert all(len(q["options"])==3 and len(set(q["options"]))==3 and q["rationale"] for q in cq)
    for p in (NUM_HTML,CON_HTML):
        t=p.read_text(); assert "@page" in t and "A4" in t and "http://" not in t and "https://" not in t
    assert NUM_HTML.read_text().count('class="question')>=80
    assert CON_HTML.read_text().count('class="card"')==40
    print("PASS: independently verified 80 numerical answers")
    print(f"PASS: {secondary} inverse/reconstruction checks")
    print("PASS: 8 numerical blocks each have exact 3/5/2 allocation")
    print("PASS: concept mix 12/20/8 and answers A/B/C = 14/13/13")
    print("PASS: both HTML artifacts are self-contained A4 documents")


if __name__=="__main__": main()
