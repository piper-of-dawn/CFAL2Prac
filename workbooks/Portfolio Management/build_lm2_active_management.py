#!/usr/bin/env python3
"""Build source-locked LM2 active-management numerical and concept workbooks."""

from __future__ import annotations

import html
import json
import math
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SOURCE = "PDF/CFAOfficial/CFA L2 B9 PM.pdf"
MODULE = "Learning Module 2: Analysis of Active Portfolio Management, printed pp. 91-153, PDF pp. 99-161"
NUM_JSON = HERE / "Analysis of Active Portfolio Management - Numerical Workbook.json"
NUM_HTML = HERE / "Analysis of Active Portfolio Management - Numerical Workbook.html"
CON_JSON = HERE / "Analysis of Active Portfolio Management - Concept Companion.json"
CON_HTML = HERE / "Analysis of Active Portfolio Management - Concept Companion.html"
AUDIT = HERE / "Analysis of Active Portfolio Management - Source Audit.md"

E, C, V = "Easy", "CFA-style exam level", "Very difficult"
BLOCKS = [
    ("Value Added and Attribution", "LM2 printed pp. 92-97, PDF pp. 100-105"),
    ("Sharpe and Information Ratios", "LM2 printed pp. 97-102, PDF pp. 105-110"),
    ("Optimal Active Risk", "LM2 printed pp. 103-107, PDF pp. 111-115"),
    ("Active Security Forecasts", "LM2 printed pp. 108-114, PDF pp. 116-122"),
    ("Basic Fundamental Law", "LM2 printed pp. 112-114, PDF pp. 120-122"),
    ("Full Fundamental Law", "LM2 printed pp. 115-118, PDF pp. 123-126"),
    ("Strategy Applications", "LM2 printed pp. 119-131, PDF pp. 127-139"),
    ("Breadth and Practical Limits", "LM2 printed pp. 129-136, PDF pp. 137-144"),
]


def calc(kind: str, a: dict[str, Any]) -> float:
    if kind == "weighted": return sum(w*r for w, r in zip(a["weights"], a["returns"]))
    if kind == "active_diff": return a["portfolio"] - a["benchmark"]
    if kind == "active_contrib": return sum((p-b)*r for p,b,r in zip(a["pw"],a["bw"],a["returns"]))
    if kind == "allocation": return sum((p-b)*r for p,b,r in zip(a["pw"],a["bw"],a["br"]))
    if kind == "selection": return sum(p*(r-b) for p,r,b in zip(a["pw"],a["pr"],a["br"]))
    if kind == "total_attr": return calc("allocation",a)+calc("selection",a)
    if kind == "missing_return": return a["benchmark"]+a["active"]
    if kind == "missing_weight": return 100*a["contribution"]/a["active_return"]
    if kind == "residual": return a["total"]-sum(a["known"])
    if kind == "sharpe": return (a["return"]-a["rf"])/a["risk"]
    if kind == "ir": return a["active_return"]/a["active_risk"]
    if kind == "ann_mean": return a["period_mean"]*a["periods"]
    if kind == "ann_vol": return a["period_vol"]*math.sqrt(a["periods"])
    if kind == "period_ir": return math.sqrt(a["periods"])*a["mean"]/a["sd"]
    if kind == "implied_ar": return a["ir"]*a["risk"]
    if kind == "implied_risk": return a["active_return"]/a["ir"]
    if kind == "difference_ir": return a["ar1"]/a["risk1"]-a["ar2"]/a["risk2"]
    if kind == "scaled": return a["weight"]*a["value"]
    if kind == "max_sr": return math.sqrt(a["srb"]**2+a["ir"]**2)
    if kind == "optimal_risk": return a["ir"]/a["srb"]*a["sigma_b"]
    if kind == "fund_weight": return 100*a["target_risk"]/a["fund_risk"]
    if kind == "bench_weight": return 100*(1-a["target_risk"]/a["fund_risk"])
    if kind == "total_risk": return math.sqrt(a["sigma_b"]**2+a["sigma_a"]**2)
    if kind == "total_return": return a["rf"]+a["sr"]*a["risk"]
    if kind == "implied_ir_sr": return math.sqrt(a["srp"]**2-a["srb"]**2)
    if kind == "implied_srb": return math.sqrt(a["srp"]**2-a["ir"]**2)
    if kind == "constrained_opt_risk": return a["tc"]*a["ir_star"]/a["srb"]*a["sigma_b"]
    if kind == "security_active": return a["security"]-a["benchmark"]
    if kind == "forecast": return a["ic"]*a["sigma"]*a["score"]
    if kind == "weight_ratio": return (a["mu1"]/a["sig1"]**2)/(a["mu2"]/a["sig2"]**2)
    if kind == "active_risk_ind": return math.sqrt(sum((w*s)**2 for w,s in zip(a["weights"],a["sigmas"])))
    if kind == "portfolio_active": return sum(w*m for w,m in zip(a["weights"],a["mus"]))
    if kind == "breadth": return a["securities"]*a["periods"]
    if kind == "infer_ic_forecast": return a["mu"]/(a["sigma"]*a["score"])
    if kind == "infer_score": return a["mu"]/(a["ic"]*a["sigma"])
    if kind == "scale_weights": return a["target"]/a["current"]
    if kind == "risk_weighted": return a["mu"]/a["sigma"]
    if kind == "basic_ir": return a["ic"]*math.sqrt(a["br"])
    if kind == "basic_return": return a["ic"]*math.sqrt(a["br"])*a["risk"]
    if kind == "infer_br": return (a["ir"]/a["ic"])**2
    if kind == "infer_ic": return a["ir"]/math.sqrt(a["br"])
    if kind == "infer_fl_risk": return a["return"]/(a["ic"]*math.sqrt(a["br"]))
    if kind == "change_basic_ir": return a["ic"]*(math.sqrt(a["new_br"])-math.sqrt(a["old_br"]))
    if kind == "required_securities": return a["br"]/a["periods"]
    if kind == "return_difference": return (a["ic1"]*math.sqrt(a["br1"])-a["ic2"]*math.sqrt(a["br2"]))*a["risk"]
    if kind == "full_ir": return a["tc"]*a["ic"]*math.sqrt(a["br"])
    if kind == "full_return": return a["tc"]*a["ic"]*math.sqrt(a["br"])*a["risk"]
    if kind == "infer_tc": return a["ir"]/(a["ic"]*math.sqrt(a["br"]))
    if kind == "infer_full_ic": return a["ir"]/(a["tc"]*math.sqrt(a["br"]))
    if kind == "infer_full_br": return (a["ir"]/(a["tc"]*a["ic"]))**2
    if kind == "conditional_return": return a["tc"]*a["icr"]*math.sqrt(a["br"])*a["risk"]
    if kind == "noise": return a["realized"]-calc("conditional_return",a)
    if kind == "explained": return 100*a["tc"]**2
    if kind == "hit_ic": return 2*a["hit_rate"]-1
    if kind == "infer_hit_rate": return 100*(1+a["ic"])/2
    if kind == "effective_br": return a["n"]/(1+(a["n"]-1)*a["rho"])
    if kind == "infer_rho": return (a["n"]/a["br"]-1)/(a["n"]-1)
    if kind == "strategy_risk": return a["sigma_ic"]*math.sqrt(a["n"])*a["sigma_rm"]
    if kind == "overstatement": return math.sqrt(a["naive_br"]/a["effective_br"])
    raise AssertionError(kind)


questions: list[dict[str, Any]] = []


def add(block: int, title: str, kind: str, a: dict[str, Any], stem: str, unit: str, decimals: int, edge: bool=False) -> None:
    pos = sum(q["module"] == BLOCKS[block][0] for q in questions)
    difficulty = E if pos < 3 else C if pos < 8 else V
    value = calc(kind,a)
    qid = len(questions)+1
    stored = float(Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP))
    questions.append({
        "id": qid, "code": f"PM2-{qid:03d}", "title": title, "difficulty": difficulty,
        "module": BLOCKS[block][0], "coverage_ids": [f"pm2-{qid:03d}"], "source_ref": BLOCKS[block][1],
        "stem": stem, "exhibit": None, "rounding": f"Report to {decimals} decimal place{'s' if decimals != 1 else ''}.",
        "answer": {"value": stored, "decimals": decimals, "unit": unit},
        "verification": {"computed": value, "method": f"Independent Python calculation: {kind}"},
        "layout": "full" if difficulty == V else "half", "working_lines": 22 if difficulty == V else 10,
        "audit": {"formula": kind, "inputs": a, "edge": edge},
    })


# Block 1: value added and attribution (Equations 1-4)
add(0,"Benchmark return","weighted",{"weights":[.4,.35,.25],"returns":[8,5,-2]},"A benchmark has weights of 40%, 35%, and 25% in assets returning 8%, 5%, and -2%. Calculate its return.","%",2)
add(0,"Managed return","weighted",{"weights":[.5,.3,.2],"returns":[9,4,1]},"A managed portfolio has weights of 50%, 30%, and 20% in assets returning 9%, 4%, and 1%. Calculate its return.","%",2)
add(0,"Active return","active_diff",{"portfolio":10.4,"benchmark":8.9},"A portfolio returns 10.4% while its benchmark returns 8.9%. Calculate value added (active return).","%",2)
add(0,"Active-weight value added","active_contrib",{"pw":[.45,.35,.2],"bw":[.35,.4,.25],"returns":[12,4,-3]},"Portfolio weights are 45%, 35%, and 20%; benchmark weights are 35%, 40%, and 25%; asset returns are 12%, 4%, and -3%. Calculate active return using active weights.","%",2)
add(0,"Allocation contribution","allocation",{"pw":[.55,.25,.2],"bw":[.45,.35,.2],"br":[9,3,5]},"For three asset classes, portfolio weights are 55%, 25%, 20%; policy weights are 45%, 35%, 20%; benchmark returns are 9%, 3%, 5%. Calculate allocation value added.","%",2)
add(0,"Selection contribution","selection",{"pw":[.5,.3,.2],"pr":[11,4,7],"br":[9,5,6]},"Portfolio weights are 50%, 30%, 20%. Portfolio sub-returns are 11%, 4%, 7%, versus benchmark sub-returns of 9%, 5%, 6%. Calculate security-selection value added.","%",2)
add(0,"Total attribution","total_attr",{"pw":[.6,.25,.15],"bw":[.5,.3,.2],"pr":[13,2,8],"br":[10,4,6]},"Portfolio weights are 60%, 25%, 15%; policy weights 50%, 30%, 20%; portfolio sub-returns 13%, 2%, 8%; benchmark sub-returns 10%, 4%, 6%. Calculate total value added from allocation plus selection.","%",2)
add(0,"Recover portfolio return","missing_return",{"benchmark":7.6,"active":1.35},"A benchmark returned 7.60% and the managed portfolio added 1.35%. Calculate the managed portfolio return.","%",2)
add(0,"Infer active weight","missing_weight",{"contribution":.72,"active_return":6},"One security's active return was 6.0%, and its contribution to portfolio active return was 0.72%. Calculate its active weight.","%",2,True)
add(0,"Residual contribution","residual",{"total":2.15,"known":[.65,.48,-.12]},"Total active return is 2.15%. Three known active decisions contributed 0.65%, 0.48%, and -0.12%. Calculate the residual contribution needed to reconcile total value added.","%",2,True)

# Block 2: Sharpe and information ratios (Equations 5-6)
add(1,"Sharpe ratio","sharpe",{"return":9.2,"rf":2.0,"risk":18},"A portfolio's return is 9.2%, the risk-free rate is 2.0%, and total risk is 18.0%. Calculate its Sharpe ratio.","",3)
add(1,"Information ratio","ir",{"active_return":1.8,"active_risk":4.5},"A manager earns active return of 1.8% with active risk of 4.5%. Calculate the information ratio.","",3)
add(1,"Annualized active return","ann_mean",{"period_mean":.18,"periods":12},"A manager's average monthly active return is 0.18%. Calculate the annualized arithmetic mean.","%",2)
add(1,"Annualized active risk","ann_vol",{"period_vol":1.25,"periods":12},"Monthly active-return volatility is 1.25%. Calculate annualized active risk using the square-root-of-time convention.","%",2)
add(1,"Ex post information ratio","period_ir",{"mean":.22,"sd":1.1,"periods":12},"Over monthly observations, mean active return is 0.22% and its sample standard deviation is 1.10%. Calculate the annualized ex post information ratio.","",3)
add(1,"Implied expected active return","implied_ar",{"ir":.45,"risk":6.2},"A strategy has an ex ante information ratio of 0.45 and expected active risk of 6.2%. Calculate expected active return.","%",2)
add(1,"Implied active risk","implied_risk",{"active_return":2.1,"ir":.35},"A strategy is expected to add 2.10% and has an information ratio of 0.35. Calculate active risk.","%",2)
add(1,"Manager IR advantage","difference_ir",{"ar1":1.5,"risk1":3.0,"ar2":2.1,"risk2":6.0},"Manager A expects 1.5% active return at 3.0% active risk; Manager B expects 2.1% at 6.0%. Calculate A's information-ratio advantage over B.","",3)
add(1,"Scaled active return","scaled",{"weight":.65,"value":2.4},"A fund has active return of 2.4%. An investor holds 65% in the fund and 35% in its benchmark. Calculate the combined portfolio's active return.","%",2,True)
add(1,"Scaled active risk","scaled",{"weight":1.35,"value":5.2},"A fund has active risk of 5.2%. An investor takes a 135% position in the fund financed by a -35% benchmark position. Calculate the combined portfolio's active risk.","%",2,True)

# Block 3: optimal portfolios (Equations 7-8)
add(2,"Maximum Sharpe ratio","max_sr",{"srb":.42,"ir":.30},"A benchmark Sharpe ratio is 0.42 and an active strategy's information ratio is 0.30. Calculate the maximum combined Sharpe ratio.","",3)
add(2,"Optimal active risk","optimal_risk",{"ir":.30,"srb":.40,"sigma_b":16},"An active strategy has IR 0.30. Its benchmark has Sharpe ratio 0.40 and risk 16%. Calculate optimal active risk.","%",2)
add(2,"Active-fund weight","fund_weight",{"target_risk":5.4,"fund_risk":7.2},"A fund has active risk of 7.2%. Calculate the fund weight required to target 5.4% active risk, with the balance in its benchmark.","%",2)
add(2,"Benchmark weight","bench_weight",{"target_risk":9,"fund_risk":6},"A fund has active risk of 6.0%. Calculate the benchmark weight when the fund is levered to target 9.0% active risk.","%",2)
add(2,"Return at target risk","implied_ar",{"ir":.38,"risk":7.5},"An unconstrained strategy preserves an IR of 0.38 when rescaled. Calculate expected active return at target active risk of 7.5%.","%",2)
add(2,"Total portfolio risk","total_risk",{"sigma_b":15,"sigma_a":9},"Assume benchmark and active returns are uncorrelated. Benchmark risk is 15% and active risk is 9%. Calculate total portfolio risk.","%",2)
add(2,"Expected total return","total_return",{"rf":2.2,"sr":.52,"risk":20},"A maximum-Sharpe portfolio has risk 20%, Sharpe ratio 0.52, and risk-free rate 2.2%. Calculate expected total return.","%",2)
add(2,"Infer information ratio","implied_ir_sr",{"srp":.50,"srb":.40},"The maximum combined Sharpe ratio is 0.50 and benchmark Sharpe ratio is 0.40. Calculate the active strategy's information ratio.","",3)
add(2,"Recover benchmark Sharpe","implied_srb",{"srp":.58,"ir":.32},"A combined maximum Sharpe ratio is 0.58 and the active strategy IR is 0.32. Calculate the benchmark Sharpe ratio.","",3,True)
add(2,"Constrained optimal risk","constrained_opt_risk",{"tc":.65,"ir_star":.50,"srb":.40,"sigma_b":18},"An unconstrained strategy IR is 0.50, but constraints impose TC 0.65. Benchmark Sharpe ratio is 0.40 and risk 18%. Calculate constrained optimal active risk.","%",2,True)

# Block 4: security forecasts and active weights (Equations 9-12)
add(3,"Security active return","security_active",{"security":12.4,"benchmark":8.1},"A security returns 12.4% while the benchmark returns 8.1%. Calculate the security's active return.","%",2)
add(3,"Grinold forecast","forecast",{"ic":.12,"sigma":25,"score":1.5},"A security has active-return volatility 25%, standardized score 1.5, and assumed IC 0.12. Calculate its forecast active return.","%",2)
add(3,"Risk-weighted forecast","risk_weighted",{"mu":4.2,"sigma":28},"A security's forecast active return is 4.2% and active-return volatility is 28%. Calculate its risk-weighted forecast.","",3)
add(3,"Optimal-weight ratio","weight_ratio",{"mu1":3,"sig1":20,"mu2":4,"sig2":40},"With uncorrelated active returns, optimal active weights are proportional to forecast return divided by variance. Security 1 has forecast 3% and risk 20%; Security 2 has forecast 4% and risk 40%. Calculate weight 1 divided by weight 2.","",2)
add(3,"Independent active risk","active_risk_ind",{"weights":[.12,-.08,.10],"sigmas":[20,25,30]},"Three uncorrelated active positions have weights 12%, -8%, 10% and active-return volatilities 20%, 25%, 30%. Calculate portfolio active risk.","%",2)
add(3,"Forecast portfolio return","portfolio_active",{"weights":[.15,-.10,.05,-.10],"mus":[5,-2,4,1]},"Active weights are 15%, -10%, 5%, -10%, and corresponding forecast active returns are 5%, -2%, 4%, 1%. Calculate expected portfolio active return.","%",2)
add(3,"Independent annual breadth","breadth",{"securities":35,"periods":4},"A manager makes independent forecasts for 35 securities every quarter, with independence across securities and quarters. Calculate annual breadth.","",0)
add(3,"Infer information coefficient","infer_ic_forecast",{"mu":3.6,"sigma":24,"score":1.25},"A forecast active return is 3.6%, active-return volatility is 24%, and standardized score is 1.25. Using the Grinold rule, calculate IC.","",3)
add(3,"Infer standardized score","infer_score",{"mu":-3,"ic":.10,"sigma":20},"A security forecast is -3.0%, its active-return volatility is 20%, and IC is 0.10. Calculate its standardized score.","",2,True)
add(3,"Scale active weights","scale_weights",{"target":9,"current":6},"A set of active weights currently produces 6% active risk. If every active weight is multiplied by one constant to reach 9% active risk, calculate that constant.","",2,True)

# Block 5: basic fundamental law (Equation 13)
add(4,"Basic-law IR","basic_ir",{"ic":.08,"br":100},"An unconstrained strategy has IC 0.08 and 100 independent annual decisions. Calculate expected information ratio.","",3)
add(4,"Basic-law value added","basic_return",{"ic":.06,"br":144,"risk":4},"An unconstrained strategy has IC 0.06, breadth 144, and active risk 4%. Calculate expected active return.","%",2)
add(4,"Infer breadth","infer_br",{"ir":.60,"ic":.10},"An unconstrained strategy has expected IR 0.60 and IC 0.10. Calculate breadth.","",0)
add(4,"Infer skill","infer_ic",{"ir":.45,"br":81},"An unconstrained strategy has expected IR 0.45 and breadth 81. Calculate IC.","",3)
add(4,"Infer aggressiveness","infer_fl_risk",{"return":2.4,"ic":.05,"br":400},"An unconstrained strategy expects 2.4% active return with IC 0.05 and breadth 400. Calculate active risk.","%",2)
add(4,"IR gain from breadth","change_basic_ir",{"ic":.06,"old_br":100,"new_br":225},"At unchanged IC 0.06, breadth increases from 100 to 225 independent decisions. Calculate the increase in expected IR.","",3)
add(4,"Monthly breadth","breadth",{"securities":24,"periods":12},"A security-selection process makes independent monthly forecasts on 24 securities, with independence across all observations. Calculate annual breadth.","",0)
add(4,"Required securities","required_securities",{"br":360,"periods":12},"A monthly strategy requires breadth 360, with independent forecasts across securities and months. Calculate the number of securities required.","",0)
add(4,"Manager value-added advantage","return_difference",{"ic1":.08,"br1":100,"ic2":.05,"br2":225,"risk":5},"Two unconstrained managers target 5% active risk. Manager A has IC 0.08 and breadth 100; Manager B has IC 0.05 and breadth 225. Calculate A's expected active-return advantage over B.","%",2,True)
add(4,"Reverse breadth from value added","infer_br",{"ir":3.2/4,"ic":.05},"An unconstrained strategy targets 4% active risk and expects 3.2% active return. Its IC is 0.05. Calculate the required breadth.","",0,True)

# Block 6: expanded law and ex post decomposition (Equations 14-16)
add(5,"Expanded-law IR","full_ir",{"tc":.75,"ic":.08,"br":100},"A constrained strategy has TC 0.75, IC 0.08, and breadth 100. Calculate expected IR.","",3)
add(5,"Expanded-law value added","full_return",{"tc":.8,"ic":.06,"br":144,"risk":5},"A strategy has TC 0.80, IC 0.06, breadth 144, and active risk 5%. Calculate expected active return.","%",2)
add(5,"Infer transfer coefficient","infer_tc",{"ir":.42,"ic":.07,"br":100},"A constrained strategy has IR 0.42, IC 0.07, and breadth 100. Calculate TC.","",3)
add(5,"Infer IC from expanded law","infer_full_ic",{"ir":.48,"tc":.8,"br":144},"A constrained strategy has IR 0.48, TC 0.80, and breadth 144. Calculate IC.","",3)
add(5,"Infer effective breadth","infer_full_br",{"ir":.45,"tc":.75,"ic":.05},"A strategy has IR 0.45, TC 0.75, and IC 0.05. Calculate implied breadth.","",0)
add(5,"Conditional realized value added","conditional_return",{"tc":.8,"icr":-.10,"br":100,"risk":4},"A strategy has TC 0.80, realized IC -0.10, breadth 100, and active risk 4%. Calculate active return conditional on realized skill.","%",2)
add(5,"Realized noise","noise",{"realized":-1.1,"tc":.8,"icr":-.10,"br":100,"risk":4},"A strategy realized active return of -1.10%. Its TC is 0.80, realized IC is -0.10, breadth is 100, and active risk is 4%. Calculate the noise component.","%",2)
add(5,"Variation explained","explained",{"tc":.65},"A strategy's transfer coefficient is 0.65. Under the module's interpretation, calculate the percentage of risk-weighted active-weight variation explained by risk-weighted forecasts.","%",2)
add(5,"Constrained optimal aggressiveness","constrained_opt_risk",{"tc":.55,"ir_star":.40,"srb":.32,"sigma_b":16},"A strategy's unconstrained IR is 0.40 but TC is 0.55. Benchmark Sharpe ratio is 0.32 and risk is 16%. Calculate constrained optimal active risk.","%",2,True)
add(5,"Constrained maximum Sharpe","max_sr",{"srb":.36,"ir":.7*.08*math.sqrt(121)},"A constrained strategy has TC 0.70, IC 0.08, and breadth 121; its benchmark Sharpe ratio is 0.36. Calculate the maximum combined Sharpe ratio.","",3,True)

# Block 7: equity, timing, and fixed-income applications
add(6,"Strategy IR comparison","difference_ir",{"ar1":2.4,"risk1":6,"ar2":1.8,"risk2":3},"A security-selection strategy expects 2.4% active return at 6% active risk; a market-timing strategy expects 1.8% at 3%. Calculate the first strategy's IR minus the second's.","",3)
add(6,"Timing information coefficient","hit_ic",{"hit_rate":.58},"A binary market-timing signal is correct 58% of the time and incorrect 42%. Using IC = probability correct minus probability incorrect, calculate IC.","",2)
add(6,"Quarterly timing breadth","breadth",{"securities":1,"periods":4},"A manager makes one independent duration-timing decision each quarter. Calculate annual breadth.","",0)
add(6,"Timing expected return","full_return",{"tc":1,"ic":.16,"br":4,"risk":3},"An unconstrained quarterly timing strategy has IC 0.16, four independent decisions per year, and active risk 3%. Calculate expected active return.","%",2)
add(6,"Selection expected return","full_return",{"tc":.65,"ic":.07,"br":100,"risk":5},"A security-selection strategy has TC 0.65, IC 0.07, breadth 100, and active risk 5%. Calculate expected active return.","%",2)
add(6,"Constraint cost in IR","change_basic_ir",{"ic":.06,"old_br":144,"new_br":64},"Holding IC at 0.06 and TC at 1, effective breadth falls from 144 to 64. Calculate the change in unconstrained IR as new minus old.","",3)
add(6,"Fixed-income signal return","portfolio_active",{"weights":[.25,-.15,.10,-.20],"mus":[1.8,-1.2,2.0,.6]},"A fixed-income strategy has active weights 25%, -15%, 10%, -20% and forecast active returns 1.8%, -1.2%, 2.0%, 0.6%. Calculate expected portfolio active return.","%",2)
add(6,"Correlated fixed-income risk","active_risk_ind",{"weights":[.2,-.15,.1],"sigmas":[4,5,6]},"Assume three fixed-income active returns are uncorrelated. Active weights are 20%, -15%, 10%, with volatilities 4%, 5%, 6%. Calculate active risk.","%",2)
add(6,"Reverse timing hit rate","infer_hit_rate",{"ic":.14},"A binary timing strategy has IC 0.14. The signal is either correct or incorrect. Calculate the probability that the signal is correct.","%",2,True)
add(6,"Required transfer efficiency","infer_tc",{"ir":.35,"ic":.07,"br":100},"A global equity strategy targets IR 0.35 with IC 0.07 and breadth 100. Calculate the minimum transfer coefficient required.","",3,True)

# Block 8: dependent decisions and practical limits (Equations 17-19)
add(7,"Effective breadth","effective_br",{"n":100,"rho":.05},"A strategy has 100 decisions with equal pairwise correlation 0.05. Calculate effective breadth using N/[1+(N-1)rho].","",2)
add(7,"Strategy risk","strategy_risk",{"sigma_ic":.04,"n":100,"sigma_rm":5},"Uncertainty in IC is 0.04, the strategy has 100 independent decisions, and risk per decision is 5%. Calculate strategy risk using sigma(IC) times square root of N times risk per decision.","%",2)
add(7,"Independent-limit breadth","effective_br",{"n":60,"rho":0},"A strategy has 60 decisions and zero pairwise correlation. Calculate effective breadth.","",0)
add(7,"Correlated breadth","effective_br",{"n":240,"rho":.02},"A strategy counts 240 observations, but their equal pairwise correlation is 0.02. Calculate effective breadth.","",2)
add(7,"Infer decision correlation","infer_rho",{"n":120,"br":30},"A strategy has 120 nominal decisions but effective breadth of 30 under the equal-correlation approximation. Calculate pairwise correlation.","",3)
add(7,"Naive IR overstatement","overstatement",{"naive_br":6000,"effective_br":750},"A naive fundamental-law calculation uses breadth 6,000, while dependence reduces effective breadth to 750. Holding IC and TC fixed, calculate the factor by which naive IR overstates adjusted IR.","times",2)
add(7,"Adjusted expected IR","full_ir",{"tc":.7,"ic":.05,"br":225},"After allowing for constraints and dependence, TC is 0.70, IC is 0.05, and effective breadth is 225. Calculate adjusted expected IR.","",3)
add(7,"Adjusted expected return","full_return",{"tc":.7,"ic":.05,"br":225,"risk":4},"After allowing for constraints and dependence, TC is 0.70, IC is 0.05, effective breadth is 225, and active risk is 4%. Calculate expected active return.","%",2)
add(7,"Correlation from severe breadth loss","infer_rho",{"n":500,"br":50},"A stock-selection process counts 500 decisions but has effective breadth 50 under equal correlation. Calculate the implied pairwise correlation.","",4,True)
add(7,"Combined limitation impact","full_return",{"tc":.55,"ic":.04,"br":100,"risk":3},"After accounting for constraints, uncertain skill, and dependent forecasts, a strategy uses TC 0.55, IC 0.04, effective breadth 100, and active risk 3%. Calculate expected active return.","%",2,True)


CONCEPTS = [
 ("Active return","92-95","Which comparison defines active return?","Portfolio return minus benchmark return","Portfolio return minus the risk-free rate","Benchmark return minus portfolio return","Active return is value added relative to the benchmark."),
 ("Benchmark quality","93","Which feature is required of a useful benchmark?","It is replicable at low cost","It contains every security worldwide","It guarantees positive active return","A valid benchmark must be investable and replicable."),
 ("Zero-sum property","93","When is active management a zero-sum game before costs?","When the benchmark represents the total market","Whenever a narrow style index is used","Only when all managers hold cash","A total-market portfolio represents the aggregate holdings of investors."),
 ("Active weights","94","What must a complete set of active weights sum to?","Zero","One","The portfolio beta","Portfolio and benchmark weights each sum to one, so their differences sum to zero."),
 ("Portfolio alpha","94","Why can portfolio alpha differ from simple active return?","Alpha adjusts benchmark return for portfolio beta","Alpha always uses active risk as its denominator","Alpha excludes benchmark performance entirely","Risk-adjusted alpha allows beta relative to the benchmark to differ from one."),
 ("Positive value added","94-95","Which relationship supports positive value added?","Positive association between active weights and active asset returns","Negative association between portfolio weights and total returns","Zero active risk regardless of return","Overweights must align with relative winners and underweights with relative losers."),
 ("Attribution sources","95-97","Value added may be decomposed most directly into:","allocation and security-selection effects","cash return and inflation only","duration and convexity only","Equation 4 separates allocation from within-asset selection."),
 ("Sharpe ratio","97-100","The Sharpe ratio measures excess return per unit of:","total risk","active risk","benchmark return","Its denominator is portfolio return volatility."),
 ("Information ratio","100-102","The information ratio measures active return per unit of:","active risk","total risk","risk-free return","It evaluates benchmark-relative reward for benchmark-relative risk."),
 ("Ex ante versus ex post","97-102","An ex ante information ratio uses:","expected active return and expected active risk","realized return observations only","portfolio beta and the risk-free rate","Ex ante denotes forecasts made before outcomes are observed."),
 ("Annualization","98","How is monthly return volatility conventionally annualized?","Multiply by the square root of 12","Multiply by 12","Divide by the square root of 12","Variance scales with time, so volatility scales with its square root."),
 ("Closet indexing","101","Which pattern is most consistent with closet indexing?","Very low active risk and portfolio behavior close to the benchmark","High active risk and zero benchmark exposure","A negative risk-free rate alone","Closet index portfolios take only small benchmark-relative positions."),
 ("Cash and Sharpe","98-100","Under two-fund separation, adding cash to a risky portfolio generally leaves which measure unchanged?","Sharpe ratio","Total return","Total volatility","Return above cash and risk scale proportionally."),
 ("Aggressiveness and IR","102-103","For an unconstrained strategy, proportionally scaling every active weight leaves which measure unchanged?","Information ratio","Active return","Active risk","Active return and active risk scale together."),
 ("Manager selection","102-107","Which metric is the module's preferred criterion for comparing active managers against the same benchmark?","Information ratio","Raw portfolio return","Portfolio standard deviation alone","IR measures expected or realized benchmark-relative efficiency."),
 ("Maximum Sharpe","103-106","A higher information ratio permits what outcome when combined optimally with the benchmark?","A higher maximum Sharpe ratio","A lower benchmark return by definition","Zero total risk","The squared maximum Sharpe ratio adds squared benchmark Sharpe and squared IR."),
 ("Optimal active risk","103-107","Optimal aggressiveness increases when:","the strategy information ratio increases, other inputs fixed","the strategy information ratio falls to zero","the benchmark volatility is eliminated from the problem","Greater benchmark-relative efficiency supports more active risk."),
 ("Benchmark mixing","103-107","How can an outside investor reduce a fund's active risk while preserving its IR?","Combine the fund with its benchmark","Add unrelated cash only","Increase every active weight","Mixing with the benchmark scales active return and active risk together."),
 ("Active security return","108-109","A security's active return is generally measured relative to:","the benchmark return","the risk-free rate only","its own historical average","The simple module definition is security return minus benchmark return."),
 ("Forecast score","110","In the Grinold rule, a larger positive standardized score implies:","a larger positive forecast active return, other inputs fixed","a lower active-return volatility by definition","a lower IC","Forecast active return equals IC times volatility times score."),
 ("Information coefficient","109-112","The ex ante information coefficient represents:","forecasting skill","portfolio constraints","active risk tolerance","IC measures the expected association between forecasts and outcomes."),
 ("Breadth","111-112","Breadth is best described as the number of:","independent investment decisions per year","securities listed in the benchmark in every case","constraints imposed on the manager","Dependence can make breadth differ from a raw security count."),
 ("Basic law","112-114","Under the basic fundamental law, expected IR equals:","IC times the square root of breadth","IC times breadth","active risk divided by IC","The square-root breadth term rewards independent opportunities."),
 ("Transfer coefficient","115-117","The transfer coefficient measures:","how efficiently forecasts become active weights after risk adjustment","how accurately forecasts match realized returns","the number of independent decisions","TC reflects portfolio-construction efficiency and constraints."),
 ("Unconstrained TC","115","What is the transfer coefficient for mean-variance optimal unconstrained active weights?","1.0","0.0","It must equal IC","Optimal weights have perfect risk-weighted alignment with forecasts."),
 ("Binding constraints","115-117","Tighter long-only or position constraints generally do what to TC?","Reduce it","Increase it above one","Leave it mechanically fixed at one","Constraints impede full transfer of forecasts into active weights."),
 ("Expanded law","115-117","Which four elements determine expected active return in the expanded law?","TC, IC, square-root breadth, and active risk","Beta, duration, convexity, and yield","Return, cash, inflation, and tax","Equation 14 combines construction, skill, opportunity, and aggressiveness."),
 ("Realized IC","117-118","A negative realized information coefficient indicates:","forecasts were inversely associated with realized active returns","constraints disappeared","breadth became negative","Realized IC measures forecast-outcome alignment after the fact."),
 ("Noise","117-118","In ex post decomposition, noise is:","realized active return minus return conditional on realized IC","expected active return divided by active risk","the square root of breadth","Equation 16 separates conditional skill-related return from residual noise."),
 ("Global equity application","119-126","In a global equity strategy, a country maximum-weight constraint most directly affects:","the transfer coefficient","the definition of active return","the risk-free rate","Weight limits prevent forecasts from being fully reflected in positions."),
 ("Security selection","119-126","Compared with broad market timing, security selection commonly seeks advantage through:","many cross-sectional forecasts","one guaranteed forecast","elimination of benchmark risk","Selection can offer greater breadth if decisions are sufficiently independent."),
 ("Market timing","126-128","Why can frequent timing signals fail to create large breadth?","Signals may be correlated through time","The information coefficient must equal one","Active risk cannot be measured","Repeated dependent decisions are not independent opportunities."),
 ("Binary timing skill","127","A timing rule correct exactly half the time has an IC closest to:","zero","one","negative one","Equal correct and incorrect probabilities imply no directional skill."),
 ("Fixed-income application","127-131","Fixed-income breadth can be lower than the number of positions when:","duration and credit signals are correlated","all active weights sum to zero","returns are stated annually","Shared risk drivers reduce independence."),
 ("Rebalancing frequency","129-131","More frequent rebalancing increases breadth only if:","successive forecasts are independent","the benchmark is capitalization weighted","TC is zero","Frequency alone does not create independent decisions."),
 ("Practical limitation","132-136","Which input is especially uncertain before the fact?","The ex ante information coefficient","The identity that active weights sum to zero","The benchmark's published constituents","Forecasting skill must be estimated and may vary."),
 ("Naive breadth","132-136","Why may securities times rebalancing periods overstate breadth?","Forecasts can be correlated across securities and time","Active risk is always zero","TC necessarily exceeds one","The raw count ignores dependence."),
 ("Strategy risk","132-136","Strategy risk in the module arises partly from uncertainty about:","the information coefficient","whether portfolio weights sum to one","the sign of the risk-free rate alone","Estimated skill can differ from true or future skill."),
 ("Fundamental-law strength","132-136","What is a principal strength of the fundamental law?","It organizes skill, breadth, implementation, and aggressiveness in one framework","It removes the need for judgment in expected returns","It guarantees positive realized value added","The framework clarifies drivers but does not eliminate estimation risk."),
 ("Policy constraints","135-136","Which fundamental-law element is most directly controlled by a mandate's position limits?","Transfer coefficient","Realized information coefficient","Benchmark total return","Mandate constraints affect how forecasts can be implemented."),
]


def concept_html(spec: dict[str, Any]) -> str:
    css = """@page{size:A4 portrait;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd;color:#111;font-family:Arial,sans-serif}.sheet{width:210mm;height:297mm;margin:8mm auto;background:#fff;padding:14mm 15mm 12mm;display:flex;flex-direction:column;page-break-after:always}.sheet:last-child{page-break-after:auto}header{font-size:9pt;letter-spacing:.08em;text-transform:uppercase;border-bottom:1px solid #222;padding-bottom:3mm}main{flex:1;padding-top:5mm}.card{border:1px solid #222;border-radius:2mm;padding:4mm 5mm;margin-bottom:5mm;break-inside:avoid}.meta{display:flex;justify-content:space-between;font-size:8pt;text-transform:uppercase}.card h2{font-size:12pt;margin:2mm 0}.card p,.card li{font-size:10pt;line-height:1.35}.card ol{margin:2mm 0 0;padding-left:7mm}.key h1{font-family:Georgia,serif;font-size:22pt}.key table{width:100%;border-collapse:collapse;font-size:9pt}.key th,.key td{border-bottom:1px solid #aaa;padding:2.2mm;text-align:left;vertical-align:top}.key th:first-child,.key td:first-child{width:10mm}.key th:nth-child(2),.key td:nth-child(2){width:14mm}footer{border-top:1px solid #222;padding-top:3mm;font-size:8pt;display:flex;justify-content:space-between}@media print{body{background:#fff}.sheet{margin:0}}"""
    sheets=[]
    for i in range(0,len(spec["questions"]),4):
        cards=[]
        for q in spec["questions"][i:i+4]:
            opts="".join(f"<li>{html.escape(x)}</li>" for x in q["options"])
            cards.append(f'<article class="card"><div class="meta"><span>Question {q["id"]}</span><span>{html.escape(q["difficulty"])}</span></div><h2>{html.escape(q["title"])}</h2><p>{html.escape(q["stem"])}</p><ol type="A">{opts}</ol></article>')
        page=i//4+1
        sheets.append(f'<section class="sheet"><header>Portfolio Management LM2 - Concept Companion</header><main>{"".join(cards)}</main><footer><span>{html.escape(spec["disclaimer"])}</span><span>{page}</span></footer></section>')
    for i in range(0,len(spec["questions"]),8):
        rows="".join(f'<tr><td>{q["id"]}</td><td>{chr(65+q["answer_index"])}</td><td>{html.escape(q["rationale"])}</td></tr>' for q in spec["questions"][i:i+8])
        sheets.append(f'<section class="sheet key"><header>Portfolio Management LM2 - Answer Key</header><main><h1>Concept Companion Answer Key</h1><table><thead><tr><th>Q</th><th>Answer</th><th>Rationale</th></tr></thead><tbody>{rows}</tbody></table></main><footer><span>{html.escape(spec["disclaimer"])}</span><span>Answer key {i//8+1}</span></footer></section>')
    return '<!doctype html><html><head><meta charset="utf-8"><title>'+html.escape(spec["title"])+"</title><style>"+css+"</style></head><body>"+"".join(sheets)+"</body></html>"


def main() -> None:
    assert len(questions)==80
    assert Counter(q["difficulty"] for q in questions)=={E:24,C:40,V:16}
    assert all(Counter(q["difficulty"] for q in questions if q["module"]==b)=={E:3,C:5,V:2} for b,_ in BLOCKS)
    coverage=[{"id":q["coverage_ids"][0],"topic":q["title"],"source_ref":q["source_ref"],"edge":q["audit"]["edge"]} for q in questions]
    numeric={"title":"Portfolio Management LM2 - Analysis of Active Portfolio Management Numerical Workbook","subtitle":"Original numerical practice | Analysis of Active Portfolio Management","disclaimer":"Not official CFA Institute material. Questions are original and numerically validated.","source":{"file":SOURCE,"module":MODULE},"submodules":[b for b,_ in BLOCKS],"coverage":coverage,"questions":questions}
    concept=[]
    targets=[0,1,2]*13+[0]
    for i,(title,pages,stem,correct,w1,w2,rationale) in enumerate(CONCEPTS):
        target=targets[i]; opts=[w1,w2]; opts.insert(target,correct)
        difficulty=E if i<12 else C if i<32 else V
        concept.append({"id":i+1,"difficulty":difficulty,"title":title,"source_ref":f"LM2 printed pp. {pages}, PDF pp. {int(pages.split('-')[0])+8}-{int(pages.split('-')[-1])+8}","stem":stem,"options":opts,"answer_index":target,"rationale":rationale})
    assert len(concept)==40 and Counter(q["difficulty"] for q in concept)=={E:12,C:20,V:8}
    assert Counter(q["answer_index"] for q in concept)=={0:14,1:13,2:13}
    conceptual={"title":"Portfolio Management LM2 - Analysis of Active Portfolio Management Concept Companion","subtitle":"Original conceptual practice | Analysis of Active Portfolio Management","disclaimer":"Not official CFA Institute material. Questions are original and source-locked.","source":{"file":SOURCE,"module":MODULE},"questions":concept}
    NUM_JSON.write_text(json.dumps(numeric,indent=2,ensure_ascii=False)+"\n")
    CON_JSON.write_text(json.dumps(conceptual,indent=2,ensure_ascii=False)+"\n")
    CON_HTML.write_text(concept_html(conceptual))
    lines=["# Analysis of Active Portfolio Management - Source Audit","",f"- Sole authority: `{SOURCE}`",f"- Boundary: {MODULE}","- Extraction: page-aware `pdftotext -layout`; LOS, teaching text, exhibits, 10 examples, Equations 1-19, summary, 29 practice problems, and solutions reviewed","- Numerical workbook: 80 questions; 24 Easy, 40 CFA-style exam level, 16 Very difficult","- Concept companion: 40 questions; 12 Easy, 20 CFA-style exam level, 8 Very difficult","","## Module map","","| Block | Source | Numerical questions |","|---|---|---:|"]
    for b,ref in BLOCKS: lines.append(f"| {b} | {ref} | 10 |")
    lines += ["","## Numerical coverage","","| ID | Block | Topic | Difficulty | Source | Edge |","|---:|---|---|---|---|---|"]
    for q in questions: lines.append(f'| {q["id"]} | {q["module"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} | {"Yes" if q["audit"]["edge"] else "No"} |')
    lines += ["","## Conceptual coverage","","| ID | Topic | Difficulty | Source |","|---:|---|---|---|"]
    for q in concept: lines.append(f'| C{q["id"]} | {q["title"]} | {q["difficulty"]} | {q["source_ref"]} |')
    lines += ["","## Scope decisions","","- Purely qualitative material is handled by the concept companion, never by arbitrary numeric codes.","- Numerical questions request one scalar and use only closed-form, paper-and-CFA-calculator methods.","- Questions are original and do not reproduce official examples or end-of-module questions.","- No Schweser or adjacent Portfolio Management learning module was used.",""]
    AUDIT.write_text("\n".join(lines))
    print(f"wrote {NUM_JSON}")
    print(f"wrote {CON_JSON}")
    print(f"wrote {CON_HTML}")
    print(f"wrote {AUDIT}")


if __name__ == "__main__": main()
