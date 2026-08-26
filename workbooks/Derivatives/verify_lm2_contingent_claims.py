#!/usr/bin/env python3
"""Independently verify every Derivatives LM2 numerical-workbook answer."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


SPEC = Path(__file__).with_name("Valuation of Contingent Claims - Numerical Workbook.json")
DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")


def terminal(kind: str, underlying: float, strike: float) -> float:
    if kind in ("call", "payer"):
        return max(underlying - strike, 0.0)
    return max(strike - underlying, 0.0)


def european_tree(x: dict[str, Any]) -> float:
    prices = [x["S"] * x["u"] ** 2, x["S"] * x["u"] * x["d"], x["S"] * x["d"] ** 2]
    pay = [terminal(x["kind"], price, x["X"]) for price in prices]
    q = x["pi"]
    expected = q**2 * pay[0] + 2*q*(1-q)*pay[1] + (1-q)**2*pay[2]
    return expected / x["growth"]**2


def american_nodes(x: dict[str, Any]) -> tuple[float, float, float, float]:
    s, u, down, strike, q, g = x["S"], x["u"], x["d"], x["X"], x["pi"], x["growth"]
    end = [terminal(x["kind"], s*u*u, strike), terminal(x["kind"], s*u*down, strike), terminal(x["kind"], s*down*down, strike)]
    cont_u = (q*end[0] + (1-q)*end[1])/g
    cont_d = (q*end[1] + (1-q)*end[2])/g
    value_u = max(cont_u, terminal(x["kind"], s*u, strike))
    value_d = max(cont_d, terminal(x["kind"], s*down, strike))
    root = (q*value_u + (1-q)*value_d)/g
    return root, european_tree(x), value_u, value_d


def short_rate_tree(x: dict[str, Any], force_df: float | None = None, unit_notional: bool = False) -> float:
    q = x.get("pi", 0.5)
    end = [terminal(x["kind"], rate, x["X"]) for rate in x["rates2"]]
    dfu, dfd = (force_df, force_df) if force_df is not None else x["dfs1"]
    value_u = dfu * (q*end[0] + (1-q)*end[1])
    value_d = dfd * (q*end[1] + (1-q)*end[2])
    notional = 1.0 if unit_notional else x.get("NA", 1.0)
    return notional*x["df0"]*(q*value_u + (1-q)*value_d)


def bsm_plain(x: dict[str, Any], kind: str) -> float:
    bond = x["X"]*math.exp(-x["r"]*x["T"])
    if kind == "call":
        return x["S"]*x["N1"] - bond*x["N2"]
    return bond*(1-x["N2"]) - x["S"]*(1-x["N1"])


def bsm_carry(x: dict[str, Any], kind: str) -> float:
    carried_spot = x["S"]*math.exp(-x["gamma"]*x["T"])
    bond = x["X"]*math.exp(-x["r"]*x["T"])
    if kind == "call":
        return carried_spot*x["N1"] - bond*x["N2"]
    return bond*(1-x["N2"]) - carried_spot*(1-x["N1"])


def black_futures(x: dict[str, Any], kind: str, contracts: float | None = None) -> float:
    scale = math.exp(-x["r"]*x["T"])*x.get("multiplier", 1.0)
    scale *= x.get("contracts", 1.0) if contracts is None else contracts
    if kind == "call":
        inner = x["F"]*x["N1"] - x["X"]*x["N2"]
    else:
        inner = x["X"]*(1-x["N2"]) - x["F"]*(1-x["N1"])
    return scale*inner


def black_rate(x: dict[str, Any], notional: float | None = None, expiry_only: bool = False) -> float:
    na = x["NA"] if notional is None else notional
    horizon = x["texp"] if expiry_only else x["texp"]+x["tm"]
    scale = na*x["AP"]*math.exp(-x["r"]*horizon)
    if x["kind"] == "call":
        inner = x["FRA"]*x["N1"] - x["X"]*x["N2"]
    else:
        inner = x["X"]*(1-x["N2"]) - x["FRA"]*(1-x["N1"])
    return scale*inner


def black_swaption(x: dict[str, Any], notional: float | None = None) -> float:
    na = x["NA"] if notional is None else notional
    scale = na*x["AP"]*sum(x["pvs"])
    if x["kind"] == "payer":
        inner = x["Rfix"]*x["N1"] - x["X"]*x["N2"]
    else:
        inner = x["X"]*(1-x["N2"]) - x["Rfix"]*(1-x["N1"])
    return scale*inner


def secondary(formula: str, x: dict[str, Any]) -> float:
    if formula == "call_payoff": return max(x["S"]-x["X"], 0)*x.get("units", 1)
    if formula == "put_payoff": return max(x["X"]-x["S"], 0)*x.get("units", 1)
    if formula == "time_value": return x["premium"]-terminal(x["kind"], x["S"], x["X"])
    if formula == "node_price": return x["factor"]*x["S"]
    if formula == "factor": return x["node"]/x["S"]
    if formula in ("hedge", "two_node_hedge"):
        if formula == "hedge": return (x["Ou"]-x["Od"])/(x["Su"]-x["Sd"])
        return (x["Ouu"]-x["Oud"])/(x["Suu"]-x["Sud"])
    if formula == "rn_probability": return 100*(x["growth"]-x["down"])/(x["up"]-x["down"])
    if formula in ("one_rn_value", "two_node_value", "rate_node"):
        value = x["pi"]*x["Ou"]+(1-x["pi"])*x["Od"]
        return value*x["df"] if formula == "rate_node" else value/x["growth"]
    if formula == "one_replication":
        shares = (x["Ou"]-x["Od"])/(x["Su"]-x["Sd"])
        loan = (shares*x["Sd"]-x["Od"])/x["growth"]
        return shares*x["S"]-loan
    if formula == "parity_put": return x["call"]+x["X"]/x["growth"]-x["S"]
    if formula == "one_arbitrage":
        fair = (x["pi"]*x["Ou"]+(1-x["pi"])*x["Od"])/x["growth"]
        return abs(x["market"]-fair)*x["contracts"]*x.get("multiplier", 1)
    if formula == "reverse_down_payoff": return (x["value"]*x["growth"]-x["pi"]*x["Ou"])/(1-x["pi"])
    if formula == "terminal_node": return x["S"]*x["u"]**x["ups"]*x["down"]**(x["steps"]-x["ups"])
    if formula == "two_discount": return x["amount"]/(x["growth"]*x["growth"])
    if formula == "two_value": return european_tree(x)
    if formula == "rebalance_shares": return x["shares"]*(x["h_new"]-x["h_old"])
    if formula == "two_arbitrage": return abs(x["market"]-european_tree(x))*x["contracts"]*x.get("multiplier", 1)
    if formula == "reverse_middle_payoff":
        q = x["pi"]
        return (x["value"]*x["growth"]**2-q**2*x["Ouu"]-(1-q)**2*x["Odd"])/(2*q*(1-q))
    if formula == "exercise_premium": return max(x["exercise"]-x["continuation"], 0)
    if formula == "escrow_stock": return x["S"]-x["dividend"]/(x["growth"]**x["periods_to_dividend"])
    if formula == "american_value": return american_nodes(x)[0]
    if formula == "american_premium":
        result = american_nodes(x)
        return result[0]-result[1]
    if formula == "american_hedge":
        _, _, up_value, down_value = american_nodes(x)
        return (up_value-down_value)/(x["S"]*(x["u"]-x["d"]))
    if formula == "dividend_european_call":
        net = x["S"]-x["dividend"]/x["growth"]**x["periods_to_dividend"]
        return european_tree({**x, "S": net, "kind": "call"})
    if formula == "dividend_american_call":
        net = x["S"]-x["dividend"]/x["growth"]**x["periods_to_dividend"]
        q, g, u, d, strike = x["pi"], x["growth"], x["u"], x["down"], x["X"]
        end = [terminal("call", net*u*u, strike), terminal("call", net*u*d, strike), terminal("call", net*d*d, strike)]
        cu = (q*end[0]+(1-q)*end[1])/g
        cd = (q*end[1]+(1-q)*end[2])/g
        vu = max(cu, terminal("call", net*u+x["dividend"], strike))
        vd = max(cd, terminal("call", net*d+x["dividend"], strike))
        return (q*vu+(1-q)*vd)/g
    if formula == "dividend_boundary": return x["continuation"]+x["X"]-x["ex_div_stock"]
    if formula == "rate_from_df": return 100*(1/x["df"]-1)
    if formula == "rate_payoff": return terminal(x["kind"], x["rate"], x["X"])*x["NA"]
    if formula == "step_length": return x["T"]/x["n"]
    if formula == "rate_tree": return short_rate_tree(x)
    if formula == "rate_target_notional": return x["target"]/short_rate_tree(x, unit_notional=True)
    if formula == "rate_uniform_error": return abs(short_rate_tree(x)-short_rate_tree(x, force_df=x["wrong_df"]))
    if formula == "continuous_df": return math.exp(-(x["r"]*x["T"]))
    if formula == "normal_symmetry": return 1-x["Npos"]
    if formula == "component_difference": return x["asset_component"]-x["bond_component"]
    if formula in ("d1", "d2"):
        first = (math.log(x["S"]/x["X"])+(x["r"]+0.5*x["sigma"]**2)*x["T"])/(x["sigma"]*math.sqrt(x["T"]))
        return first if formula == "d1" else first-x["sigma"]*math.sqrt(x["T"])
    if formula == "bsm_call": return bsm_plain(x, "call")
    if formula == "bsm_put": return bsm_plain(x, "put")
    if formula == "bsm_stock_units": return x["N1"]*x["contracts"]*x.get("multiplier", 1)
    if formula == "bsm_bond_units": return x["N2"]*x["contracts"]*x.get("multiplier", 1)
    if formula == "itm_quantity": return x["N2"]*x["contracts"]*x.get("multiplier", 1)
    if formula == "bsm_arbitrage": return abs(x["market"]-bsm_plain(x, "call"))*x["contracts"]*x.get("multiplier", 1)
    if formula == "bsm_linked_put": return bsm_plain(x, "call")+x["X"]*math.exp(-x["r"]*x["T"])-x["S"]
    if formula == "carry_stock_component": return x["S"]*math.exp(-x["gamma"]*x["T"])*x["N1"]
    if formula == "carry_parity_put": return x["call"]+x["X"]*math.exp(-x["r"]*x["T"])-x["S"]*math.exp(-x["gamma"]*x["T"])
    if formula == "scale_value": return x["per_unit"]*x["units"]
    if formula == "carry_call": return bsm_carry(x, "call")
    if formula == "carry_put": return bsm_carry(x, "put")
    if formula == "carry_stock_units": return x["units"]*math.exp(-x["gamma"]*x["T"])*x["N1"]
    if formula == "currency_total": return x["notional"]*bsm_carry(x, "put" if x["option_formula"] == "carry_put" else "call")
    if formula == "target_notional": return x["target"]/bsm_carry(x, "put" if x["option_formula"] == "carry_put" else "call")
    if formula == "black_call": return black_futures(x, "call")
    if formula == "black_put": return black_futures(x, "put")
    if formula == "black_component": return x["F"]*math.exp(-x["r"]*x["T"])*x["N1"]
    if formula == "black_parity": return math.exp(-x["r"]*x["T"])*(x["F"]-x["X"])
    if formula == "black_spot_error": return math.exp(-x["r"]*x["T"])*x["N1"]*abs(x["spot"]-x["F"])
    if formula == "black_parity_arbitrage":
        gap = (x["call"]-x["put"])-math.exp(-x["r"]*x["T"])*(x["F"]-x["X"])
        return abs(gap)*x["multiplier"]*x["contracts"]
    if formula == "black_target_contracts": return x["target"]/black_futures(x, x["kind"], contracts=1)
    if formula == "accrual": return x["days"]/x["basis"]
    if formula == "settlement_df": return math.exp(-x["r"]*(x["texp"]+x["tm"]))
    if formula == "rate_option_payoff": return x["NA"]*x["AP"]*terminal(x["kind"], x["rate"], x["X"])
    if formula == "rate_black": return black_rate(x)
    if formula == "strip_sum": return math.fsum(x["premiums"])
    if formula == "cap_floor_swap": return x["cap"]-x["floor"]
    if formula == "rate_timing_error": return abs(black_rate(x)-black_rate(x, expiry_only=True))
    if formula == "pva": return math.fsum(x["pvs"])
    if formula == "swaption_component": return x["NA"]*x["AP"]*math.fsum(x["pvs"])*x["rate"]*x["N"]
    if formula == "swaption": return black_swaption(x)
    if formula == "swaption_parity": return x["NA"]*x["AP"]*math.fsum(x["pvs"])*(x["Rfix"]-x["X"])
    if formula == "callable_bond": return x["straight"]-x["receiver"]
    if formula == "swaption_target_notional": return x["target"]/black_swaption(x, notional=1)
    if formula == "delta_change": return x["delta"]*x["dS"]
    if formula == "theta_change": return x["theta_per_day"]*x["days"]
    if formula == "iv_spread_bp": return abs(x["iv1"]-x["iv2"])*100
    if formula == "delta_hedge": return -x["portfolio_delta"]/x["hedge_delta"]
    if formula == "gamma_new_delta": return x["delta"]+x["gamma"]*x["dS"]
    if formula == "delta_gamma_change": return x["delta"]*x["dS"]+(x["gamma"]*x["dS"]**2)/2
    if formula == "vega_change": return x["vega_per_point"]*x["vol_points"]*x.get("contracts", 1)
    if formula == "rho_change": return x["rho_per_point"]*x["rate_points"]*x.get("contracts", 1)
    if formula == "gamma_then_delta":
        options = -x["portfolio_gamma"]/x["hedge_gamma"]
        return -(x["portfolio_delta"]+options*x["hedge_delta"])
    if formula == "iv_from_vega": return x["initial_iv"]+x["price_change"]/x["vega_per_point"]
    raise AssertionError(f"unverified formula: {formula}")


def rounded(value: float, decimals: int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def reconstruct(formula: str, x: dict[str, Any], value: float) -> None:
    tolerance = 1e-7*max(1.0, abs(value))
    if formula == "reverse_down_payoff":
        rebuilt = (x["pi"]*x["Ou"]+(1-x["pi"])*value)/x["growth"]
        assert abs(rebuilt-x["value"]) < tolerance
    elif formula == "reverse_middle_payoff":
        q = x["pi"]
        rebuilt = (q*q*x["Ouu"]+2*q*(1-q)*value+(1-q)**2*x["Odd"])/x["growth"]**2
        assert abs(rebuilt-x["value"]) < tolerance
    elif formula == "dividend_boundary":
        assert abs((x["ex_div_stock"]+value-x["X"])-x["continuation"]) < tolerance
    elif formula == "rate_target_notional":
        assert abs(short_rate_tree(x, unit_notional=True)*value-x["target"]) < 0.01
    elif formula == "target_notional":
        per = bsm_carry(x, "put" if x["option_formula"] == "carry_put" else "call")
        assert abs(per*value-x["target"]) < 0.01
    elif formula == "black_target_contracts":
        assert abs(black_futures(x, x["kind"], contracts=value)-x["target"]) < 0.01
    elif formula == "swaption_target_notional":
        assert abs(black_swaption(x, notional=value)-x["target"]) < 0.01
    elif formula == "gamma_then_delta":
        options = -x["portfolio_gamma"]/x["hedge_gamma"]
        assert abs(x["portfolio_delta"]+options*x["hedge_delta"]+value) < tolerance
    elif formula == "iv_from_vega":
        assert abs((value-x["initial_iv"])*x["vega_per_point"]-x["price_change"]) < tolerance


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    questions = spec["questions"]
    assert len(questions) == 100
    assert len(spec["coverage"]) == 100
    assert [q["id"] for q in questions] == list(range(1, 101))
    assert len({row["id"] for row in spec["coverage"]}) == 100
    assert {q["coverage_ids"][0] for q in questions} == {row["id"] for row in spec["coverage"]}
    assert Counter(q["difficulty"] for q in questions) == Counter({"Easy": 30, "CFA-style exam level": 50, "Very difficult": 20})
    for module in spec["submodules"]:
        counts = Counter(q["difficulty"] for q in questions if q["module"] == module)
        assert counts == Counter({"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2}), (module, counts)

    forbidden = re.compile(r"\b(iterat(?:e|ion|ive)|trial[- ]and[- ]error|guess(?:ing)?|root[- ]find|optim(?:ize|ization)|simulat(?:e|ion)|calibrat(?:e|ion))\b", re.I)
    inverse_count = 0
    for question in questions:
        assert not forbidden.search(question["stem"]), question["id"]
        assert re.search(r"\b(calculate|determine)\b", question["stem"], re.I), question["id"]
        audit = question["audit"]
        computed = secondary(audit["formula"], audit["inputs"])
        expected = question["answer"]["value"]
        decimals = question["answer"]["decimals"]
        assert rounded(computed, decimals) == rounded(expected, decimals), (question["id"], computed, expected)
        before = inverse_count
        reconstruct(audit["formula"], audit["inputs"], computed)
        if audit["formula"] in {"reverse_down_payoff", "reverse_middle_payoff", "dividend_boundary", "rate_target_notional", "target_notional", "black_target_contracts", "swaption_target_notional", "gamma_then_delta", "iv_from_vega"}:
            inverse_count += 1
        print(f"PASS Q{question['id']:03d} {question['code']}: {rounded(computed, decimals)}")

    print(f"Verified {len(questions)} of {len(questions)} answers independently.")
    print("All ten submodules have exactly 3 Easy, 5 CFA-style, and 2 Very difficult questions.")
    print(f"Completed {inverse_count} explicit inverse or reconstruction checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
