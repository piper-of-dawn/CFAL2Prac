#!/usr/bin/env python3
"""Build the official-source Derivatives LM2 numerical-workbook specification."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "workbooks/Derivatives/Valuation of Contingent Claims - Numerical Workbook.json"
SOURCE = "PDF/CFAOfficial/CFA L2 B7 DERIVATIVES.pdf"

DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
MODULES = (
    "Foundations and One-Period Binomial",
    "Two-Period European Options",
    "American Options and Dividends",
    "Interest-Rate Trees and Multiperiod Models",
    "BSM Assumptions and Components",
    "BSM Equity and Currency Applications",
    "Black Futures Options",
    "Interest-Rate Options, Caps, and Floors",
    "Swaptions",
    "Greeks and Implied Volatility",
)


def payoff(kind: str, spot: float, strike: float) -> float:
    return max(0.0, spot - strike) if kind == "call" else max(0.0, strike - spot)


def two_period_european(data: dict[str, Any]) -> float:
    s, u, d, x, pi, growth = (data[key] for key in ("S", "u", "d", "X", "pi", "growth"))
    terminal = (
        payoff(data["kind"], s * u * u, x),
        payoff(data["kind"], s * u * d, x),
        payoff(data["kind"], s * d * d, x),
    )
    return (pi * pi * terminal[0] + 2 * pi * (1 - pi) * terminal[1] + (1 - pi) ** 2 * terminal[2]) / growth**2


def american_two_period(data: dict[str, Any]) -> tuple[float, float, float, float]:
    s, u, d, x, pi, growth = (data[key] for key in ("S", "u", "d", "X", "pi", "growth"))
    kind = data["kind"]
    terminal = (
        payoff(kind, s * u * u, x),
        payoff(kind, s * u * d, x),
        payoff(kind, s * d * d, x),
    )
    cont_up = (pi * terminal[0] + (1 - pi) * terminal[1]) / growth
    cont_down = (pi * terminal[1] + (1 - pi) * terminal[2]) / growth
    amer_up = max(cont_up, payoff(kind, s * u, x))
    amer_down = max(cont_down, payoff(kind, s * d, x))
    root = (pi * amer_up + (1 - pi) * amer_down) / growth
    european = two_period_european(data)
    return root, european, amer_up, amer_down


def rate_tree_value(data: dict[str, Any], wrong_uniform: bool = False) -> float:
    q = data.get("pi", 0.5)
    x = data["X"]
    na = data.get("NA", 1.0)
    terminal = [payoff(data["kind"], rate, x) for rate in data["rates2"]]
    dfs1 = data["dfs1"]
    if wrong_uniform:
        dfs1 = [data["wrong_df"], data["wrong_df"]]
    up = dfs1[0] * (q * terminal[0] + (1 - q) * terminal[1])
    down = dfs1[1] * (q * terminal[1] + (1 - q) * terminal[2])
    return na * data["df0"] * (q * up + (1 - q) * down)


def black_value(data: dict[str, Any], rate_option: bool = False, swaption: bool = False) -> float:
    n1, n2 = data["N1"], data["N2"]
    if swaption:
        factor = data["NA"] * data["AP"] * sum(data["pvs"])
        forward, strike = data["Rfix"], data["X"]
    elif rate_option:
        factor = data["NA"] * data["AP"] * math.exp(-data["r"] * (data["texp"] + data["tm"]))
        forward, strike = data["FRA"], data["X"]
    else:
        factor = data.get("multiplier", 1.0) * data.get("contracts", 1.0) * math.exp(-data["r"] * data["T"])
        forward, strike = data["F"], data["X"]
    if data["kind"] in ("call", "payer"):
        return factor * (forward * n1 - strike * n2)
    return factor * (strike * (1 - n2) - forward * (1 - n1))


def calc(name: str, d: dict[str, Any]) -> float:
    if name == "call_payoff": return payoff("call", d["S"], d["X"]) * d.get("units", 1)
    if name == "put_payoff": return payoff("put", d["S"], d["X"]) * d.get("units", 1)
    if name == "time_value": return d["premium"] - payoff(d["kind"], d["S"], d["X"])
    if name == "node_price": return d["S"] * d["factor"]
    if name == "factor": return d["node"] / d["S"]
    if name == "hedge": return (d["Ou"] - d["Od"]) / (d["Su"] - d["Sd"])
    if name == "rn_probability": return 100 * (d["growth"] - d["down"]) / (d["up"] - d["down"])
    if name == "one_rn_value": return (d["pi"] * d["Ou"] + (1 - d["pi"]) * d["Od"]) / d["growth"]
    if name == "one_replication":
        h = (d["Ou"] - d["Od"]) / (d["Su"] - d["Sd"])
        return h * d["S"] + (-h * d["Sd"] + d["Od"]) / d["growth"]
    if name == "parity_put": return d["call"] + d["X"] / d["growth"] - d["S"]
    if name == "one_arbitrage": return abs(d["market"] - calc("one_rn_value", d)) * d["contracts"] * d.get("multiplier", 1)
    if name == "reverse_down_payoff": return (d["value"] * d["growth"] - d["pi"] * d["Ou"]) / (1 - d["pi"])
    if name == "terminal_node": return d["S"] * d["u"] ** d["ups"] * d["down"] ** (d["steps"] - d["ups"])
    if name == "two_discount": return d["amount"] / d["growth"] ** 2
    if name == "two_value": return two_period_european(d)
    if name == "two_node_value": return (d["pi"] * d["Ou"] + (1 - d["pi"]) * d["Od"]) / d["growth"]
    if name == "two_node_hedge": return (d["Ouu"] - d["Oud"]) / (d["Suu"] - d["Sud"])
    if name == "rebalance_shares": return (d["h_new"] - d["h_old"]) * d["shares"]
    if name == "two_arbitrage": return abs(d["market"] - two_period_european(d)) * d["contracts"] * d.get("multiplier", 1)
    if name == "reverse_middle_payoff":
        numerator = d["value"] * d["growth"] ** 2 - d["pi"] ** 2 * d["Ouu"] - (1 - d["pi"]) ** 2 * d["Odd"]
        return numerator / (2 * d["pi"] * (1 - d["pi"]))
    if name == "exercise_premium": return max(d["exercise"] - d["continuation"], 0)
    if name == "escrow_stock": return d["S"] - d["dividend"] / d["growth"] ** d["periods_to_dividend"]
    if name == "american_value": return american_two_period(d)[0]
    if name == "american_premium":
        american, european, _, _ = american_two_period(d)
        difference = american - european
        return 0.0 if abs(difference) < 1e-12 else difference
    if name == "american_hedge":
        _, _, up, down = american_two_period(d)
        return (up - down) / (d["S"] * d["u"] - d["S"] * d["d"])
    if name == "dividend_european_call":
        shifted = {**d, "S": calc("escrow_stock", d), "kind": "call"}
        return two_period_european(shifted)
    if name == "dividend_american_call":
        shat = calc("escrow_stock", d)
        pi, growth, u, down, x = d["pi"], d["growth"], d["u"], d["down"], d["X"]
        t_uu, t_ud, t_dd = payoff("call", shat*u*u, x), payoff("call", shat*u*down, x), payoff("call", shat*down*down, x)
        cont_up = (pi*t_uu + (1-pi)*t_ud)/growth
        cont_down = (pi*t_ud + (1-pi)*t_dd)/growth
        ex_up = payoff("call", shat*u + d["dividend"], x)
        ex_down = payoff("call", shat*down + d["dividend"], x)
        return (pi*max(cont_up, ex_up) + (1-pi)*max(cont_down, ex_down))/growth
    if name == "dividend_boundary": return d["continuation"] + d["X"] - d["ex_div_stock"]
    if name == "rate_from_df": return (1 / d["df"] - 1) * 100
    if name == "rate_payoff": return payoff(d["kind"], d["rate"], d["X"]) * d["NA"]
    if name == "step_length": return d["T"] / d["n"]
    if name == "rate_node": return d["df"] * (d["pi"] * d["Ou"] + (1 - d["pi"]) * d["Od"])
    if name == "rate_tree": return rate_tree_value(d)
    if name == "rate_target_notional": return d["target"] / rate_tree_value({**d, "NA": 1.0})
    if name == "rate_uniform_error": return abs(rate_tree_value(d) - rate_tree_value(d, wrong_uniform=True))
    if name == "continuous_df": return math.exp(-d["r"] * d["T"])
    if name == "normal_symmetry": return 1 - d["Npos"]
    if name == "component_difference": return d["asset_component"] - d["bond_component"]
    if name == "d1": return (math.log(d["S"] / d["X"]) + (d["r"] + d["sigma"] ** 2 / 2) * d["T"]) / (d["sigma"] * math.sqrt(d["T"]))
    if name == "d2": return calc("d1", d) - d["sigma"] * math.sqrt(d["T"])
    if name == "bsm_call": return d["S"] * d["N1"] - d["X"] * math.exp(-d["r"] * d["T"]) * d["N2"]
    if name == "bsm_put": return d["X"] * math.exp(-d["r"] * d["T"]) * (1-d["N2"]) - d["S"] * (1-d["N1"])
    if name == "bsm_stock_units": return d["N1"] * d["contracts"] * d.get("multiplier", 1)
    if name == "bsm_bond_units": return d["N2"] * d["contracts"] * d.get("multiplier", 1)
    if name == "itm_quantity": return d["N2"] * d["contracts"] * d.get("multiplier", 1)
    if name == "bsm_arbitrage": return abs(d["market"] - calc("bsm_call", d)) * d["contracts"] * d.get("multiplier", 1)
    if name == "bsm_linked_put": return calc("bsm_call", d) + d["X"]*math.exp(-d["r"]*d["T"]) - d["S"]
    if name == "carry_stock_component": return d["S"] * math.exp(-d["gamma"] * d["T"]) * d["N1"]
    if name == "carry_parity_put": return d["call"] + d["X"]*math.exp(-d["r"]*d["T"]) - d["S"]*math.exp(-d["gamma"]*d["T"])
    if name == "scale_value": return d["per_unit"] * d["units"]
    if name == "carry_call": return d["S"]*math.exp(-d["gamma"]*d["T"])*d["N1"] - d["X"]*math.exp(-d["r"]*d["T"])*d["N2"]
    if name == "carry_put": return d["X"]*math.exp(-d["r"]*d["T"])*(1-d["N2"]) - d["S"]*math.exp(-d["gamma"]*d["T"])*(1-d["N1"])
    if name == "carry_stock_units": return math.exp(-d["gamma"]*d["T"])*d["N1"]*d["units"]
    if name == "currency_total": return calc(d["option_formula"], d) * d["notional"]
    if name == "target_notional": return d["target"] / calc(d["option_formula"], d)
    if name == "black_call": return black_value({**d, "kind": "call"})
    if name == "black_put": return black_value({**d, "kind": "put"})
    if name == "black_component": return d["F"]*math.exp(-d["r"]*d["T"])*d["N1"]
    if name == "black_parity": return math.exp(-d["r"]*d["T"])*(d["F"]-d["X"])
    if name == "black_spot_error": return math.exp(-d["r"]*d["T"])*d["N1"]*abs(d["spot"]-d["F"])
    if name == "black_parity_arbitrage": return abs((d["call"]-d["put"])-calc("black_parity", d))*d["multiplier"]*d["contracts"]
    if name == "black_target_contracts": return d["target"] / black_value({**d, "kind": d["kind"], "contracts": 1})
    if name == "accrual": return d["days"] / d["basis"]
    if name == "settlement_df": return math.exp(-d["r"]*(d["texp"]+d["tm"]))
    if name == "rate_option_payoff": return d["NA"]*d["AP"]*payoff(d["kind"], d["rate"], d["X"])
    if name == "rate_black": return black_value(d, rate_option=True)
    if name == "strip_sum": return sum(d["premiums"])
    if name == "cap_floor_swap": return d["cap"] - d["floor"]
    if name == "rate_timing_error":
        correct = black_value(d, rate_option=True)
        wrong_factor = d["NA"]*d["AP"]*math.exp(-d["r"]*d["texp"])
        wrong = wrong_factor*(d["FRA"]*d["N1"]-d["X"]*d["N2"])
        return abs(correct-wrong)
    if name == "pva": return sum(d["pvs"])
    if name == "swaption_component": return d["NA"]*d["AP"]*sum(d["pvs"])*d["rate"]*d["N"]
    if name == "swaption": return black_value(d, swaption=True)
    if name == "swaption_parity": return d["NA"]*d["AP"]*sum(d["pvs"])*(d["Rfix"]-d["X"])
    if name == "callable_bond": return d["straight"]-d["receiver"]
    if name == "swaption_target_notional": return d["target"] / black_value({**d, "NA": 1.0}, swaption=True)
    if name == "delta_change": return d["delta"]*d["dS"]
    if name == "theta_change": return d["theta_per_day"]*d["days"]
    if name == "iv_spread_bp": return abs(d["iv1"]-d["iv2"])*100
    if name == "delta_hedge": return -d["portfolio_delta"]/d["hedge_delta"]
    if name == "gamma_new_delta": return d["delta"]+d["gamma"]*d["dS"]
    if name == "delta_gamma_change": return d["delta"]*d["dS"]+0.5*d["gamma"]*d["dS"]**2
    if name == "vega_change": return d["vega_per_point"]*d["vol_points"]*d.get("contracts", 1)
    if name == "rho_change": return d["rho_per_point"]*d["rate_points"]*d.get("contracts", 1)
    if name == "gamma_then_delta":
        option_units = -d["portfolio_gamma"]/d["hedge_gamma"]
        revised_delta = d["portfolio_delta"] + option_units*d["hedge_delta"]
        return -revised_delta
    if name == "iv_from_vega": return d["initial_iv"] + d["price_change"]/d["vega_per_point"]
    raise KeyError(name)


questions_by_difficulty: dict[str, list[dict[str, Any]]] = {difficulty: [] for difficulty in DIFFICULTIES}


def add(
    code: str,
    module: str,
    difficulty: str,
    title: str,
    source_ref: str,
    stem: str,
    rounding: str,
    decimals: int,
    unit: str,
    formula: str,
    inputs: dict[str, Any],
    *,
    edge: bool = False,
    exhibit: dict[str, Any] | None = None,
    layout: str = "half",
    working_lines: int | None = None,
) -> None:
    value = calc(formula, inputs)
    question: dict[str, Any] = {
        "code": code,
        "module": module,
        "title": title,
        "difficulty": difficulty,
        "coverage_ids": [code],
        "source_ref": source_ref,
        "stem": stem,
        "exhibit": exhibit,
        "rounding": rounding,
        "answer": {"value": value, "decimals": decimals, "unit": unit},
        "verification": {"computed": value, "method": f"Primary Python formula {formula}"},
        "layout": layout,
        "audit": {"formula": formula, "inputs": inputs, "edge": edge},
    }
    if working_lines is not None:
        question["working_lines"] = working_lines
    questions_by_difficulty[difficulty].append(question)


# 1. Foundations and one-period binomial — printed pp. 81-92, PDF pp. 87-98.
add("foundation-call-expiration", MODULES[0], "Easy", "One-period - Call expiration payoff", "LM2 printed pp. 85-86, PDF pp. 91-92", "At expiration, a call covers 100 shares. The stock is 64.00 and the exercise price is 58.00. Calculate the call's total payoff.", "Round to 2 decimal places.", 2, "currency units", "call_payoff", {"S": 64.0, "X": 58.0, "units": 100})
add("foundation-put-time-value", MODULES[0], "Easy", "One-period - Put time value", "LM2 printed p. 85, PDF p. 91", "Before expiration, a European put costs 8.40. The stock is 43.00 and the exercise price is 49.00. Calculate the put's time value.", "Round to 2 decimal places.", 2, "currency units", "time_value", {"premium": 8.4, "kind": "put", "S": 43.0, "X": 49.0})
add("foundation-down-factor", MODULES[0], "Easy", "One-period - Down factor", "LM2 printed pp. 86-87, PDF pp. 92-93", "A stock is 80.00 at Time 0 and its down-state value after one period is 60.00. Calculate the binomial down factor.", "Round to 4 decimal places.", 4, "", "factor", {"node": 60.0, "S": 80.0})
add("foundation-call-hedge", MODULES[0], "CFA-style exam level", "One-period - Call hedge ratio", "LM2 printed pp. 87-89, PDF pp. 93-95", "In a one-period tree, the stock will be 126 or 78 at expiration. A call's corresponding payoffs will be 31 or 0. Calculate the call hedge ratio.", "Round to 5 decimal places.", 5, "", "hedge", {"Ou": 31.0, "Od": 0.0, "Su": 126.0, "Sd": 78.0})
add("foundation-risk-neutral-probability", MODULES[0], "CFA-style exam level", "One-period - Risk-neutral probability", "LM2 printed pp. 89-91, PDF pp. 95-97", "A one-period binomial model has an up factor of 1.28, a down factor of 0.82, and a risk-free growth factor of 1.04. Calculate the risk-neutral probability of an up move.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "rn_probability", {"growth": 1.04, "down": 0.82, "up": 1.28})
add("foundation-call-expectation", MODULES[0], "CFA-style exam level", "One-period - Expected call value", "LM2 printed pp. 89-91, PDF pp. 95-97", "A one-period European call will pay 28.00 in the up state and 0 in the down state. The risk-neutral up probability is 0.55 and the one-period risk-free growth factor is 1.03. Calculate the current call value.", "Round to 2 decimal places.", 2, "currency units", "one_rn_value", {"pi": 0.55, "Ou": 28.0, "Od": 0.0, "growth": 1.03})
add("foundation-put-replication", MODULES[0], "CFA-style exam level", "One-period - Put replication value", "LM2 printed pp. 87-90, PDF pp. 93-96", "A stock is 92.00. After one period it will be 119.60 or 69.00, while a put will pay 0 or 23.00. The risk-free growth factor is 1.025. Using the replicating-portfolio approach, calculate the put's current value.", "Round to 2 decimal places.", 2, "currency units", "one_replication", {"S": 92.0, "Su": 119.6, "Sd": 69.0, "Ou": 0.0, "Od": 23.0, "growth": 1.025})
add("foundation-put-call-parity", MODULES[0], "CFA-style exam level", "One-period - Put from parity", "LM2 printed p. 92, PDF p. 98", "A non-dividend-paying stock is 70.00. A one-period European call with exercise price 72.00 is worth 7.60, and the risk-free growth factor is 1.04. Calculate the matching European put value using put-call parity.", "Round to 2 decimal places.", 2, "currency units", "parity_put", {"call": 7.6, "X": 72.0, "growth": 1.04, "S": 70.0})
add("foundation-option-arbitrage", MODULES[0], "Very difficult", "One-period - Mispricing arbitrage profit", "LM2 printed pp. 82-91, PDF pp. 88-97", "A one-period call has up- and down-state payoffs of 36.00 and 0. The risk-neutral up probability is 0.48 and the risk-free growth factor is 1.035. The call trades for 14.80. An arbitrageur trades 2,000 otherwise identical calls against the replicating portfolio. Calculate the initial arbitrage profit.", "Round to the nearest currency unit.", 0, "currency units", "one_arbitrage", {"Ou": 36.0, "Od": 0.0, "pi": 0.48, "growth": 1.035, "market": 14.8, "contracts": 2000}, edge=True, layout="full", working_lines=22)
add("foundation-reverse-down-payoff", MODULES[0], "Very difficult", "One-period - Reconstruct down-state payoff", "LM2 printed pp. 89-91, PDF pp. 95-97", "A one-period European option is worth 9.50. Its up-state payoff is 18.00, the risk-neutral up probability is 0.40, and the one-period risk-free growth factor is 1.025. Calculate the option's down-state payoff implied by no-arbitrage valuation.", "Round to 2 decimal places.", 2, "currency units", "reverse_down_payoff", {"value": 9.5, "growth": 1.025, "pi": 0.4, "Ou": 18.0}, edge=True, layout="full", working_lines=22)


# 2. Two-period European options — printed pp. 93-96, PDF pp. 99-102.
add("two-terminal-node", MODULES[1], "Easy", "Two-period - Up-down terminal stock", "LM2 printed pp. 93-94, PDF pp. 99-100", "A stock is 75.00 with an up factor of 1.30 and a down factor of 0.80. Calculate its stock price after one up move and one down move in a recombining two-period tree.", "Round to 2 decimal places.", 2, "currency units", "terminal_node", {"S": 75.0, "u": 1.3, "down": 0.8, "ups": 1, "steps": 2})
add("two-terminal-put-payoff", MODULES[1], "Easy", "Two-period - Terminal put payoff", "LM2 printed p. 94, PDF p. 100", "At a terminal node of a two-period tree, the stock price is 42.00 and a put's exercise price is 55.00. Calculate the put payoff at that node.", "Round to 2 decimal places.", 2, "currency units", "put_payoff", {"S": 42.0, "X": 55.0})
add("two-period-discount", MODULES[1], "Easy", "Two-period - Discount terminal amount", "LM2 printed pp. 95-96, PDF pp. 101-102", "A risk-neutral expected terminal option payoff is 24.00 after two periods. The risk-free growth factor is 1.05 per period. Calculate its present value.", "Round to 2 decimal places.", 2, "currency units", "two_discount", {"amount": 24.0, "growth": 1.05})
add("two-european-call", MODULES[1], "CFA-style exam level", "Two-period - European call value", "LM2 printed pp. 93-96, PDF pp. 99-102", "A non-dividend-paying stock is 60.00, with u = 1.25 and d = 0.80. A two-period European call has exercise price 62.00. The risk-neutral up probability is 0.56 and the risk-free growth factor is 1.04 per period. Calculate the call value.", "Round to 2 decimal places.", 2, "currency units", "two_value", {"S": 60.0, "u": 1.25, "d": 0.8, "X": 62.0, "pi": 0.56, "growth": 1.04, "kind": "call"})
add("two-european-put", MODULES[1], "CFA-style exam level", "Two-period - European put value", "LM2 printed pp. 93-96, PDF pp. 99-102", "A non-dividend-paying stock is 48.00, with u = 1.35 and d = 0.72. A two-period European put has exercise price 50.00. The risk-neutral up probability is 0.50 and the risk-free growth factor is 1.03 per period. Calculate the put value.", "Round to 2 decimal places.", 2, "currency units", "two_value", {"S": 48.0, "u": 1.35, "d": 0.72, "X": 50.0, "pi": 0.5, "growth": 1.03, "kind": "put"})
add("two-up-node-value", MODULES[1], "CFA-style exam level", "Two-period - Time-1 up-node value", "LM2 printed pp. 94-95, PDF pp. 100-101", "At a Time-1 up node, a call's two possible terminal payoffs are 44.00 and 6.00. The risk-neutral up probability is 0.58 and the one-period risk-free growth factor is 1.035. Calculate the call value at the Time-1 up node.", "Round to 2 decimal places.", 2, "currency units", "two_node_value", {"pi": 0.58, "Ou": 44.0, "Od": 6.0, "growth": 1.035})
add("two-up-node-hedge", MODULES[1], "CFA-style exam level", "Two-period - Time-1 hedge ratio", "LM2 printed pp. 94-95, PDF pp. 100-101", "At the Time-1 up node, the next stock prices are 156.00 and 96.00 and the corresponding call payoffs are 61.00 and 1.00. Calculate the hedge ratio at this node.", "Round to 5 decimal places.", 5, "", "two_node_hedge", {"Ouu": 61.0, "Oud": 1.0, "Suu": 156.0, "Sud": 96.0})
add("two-dynamic-rebalance", MODULES[1], "CFA-style exam level", "Two-period - Dynamic share rebalance", "LM2 printed pp. 93-95, PDF pp. 99-101", "A call-replicating portfolio initially holds 0.46 shares per option. After an up move, its required hedge ratio becomes 0.71 shares per option. For 4,000 options, calculate the additional shares that must be purchased at that node.", "Round to the nearest share.", 0, "shares", "rebalance_shares", {"h_new": 0.71, "h_old": 0.46, "shares": 4000})
add("two-option-arbitrage", MODULES[1], "Very difficult", "Two-period - European call arbitrage", "LM2 printed pp. 93-96, PDF pp. 99-102", "A stock is 85.00, u = 1.32, d = 0.76, the exercise price is 90.00, the risk-neutral up probability is 0.52, and the risk-free growth factor is 1.025 per period. A two-period European call trades for 12.40. For 500 calls, calculate the initial arbitrage profit relative to the no-arbitrage tree value.", "Round to the nearest currency unit.", 0, "currency units", "two_arbitrage", {"S": 85.0, "u": 1.32, "d": 0.76, "X": 90.0, "pi": 0.52, "growth": 1.025, "kind": "call", "market": 12.4, "contracts": 500}, edge=True, layout="full", working_lines=24)
add("two-reconstruct-middle", MODULES[1], "Very difficult", "Two-period - Reconstruct middle payoff", "LM2 printed pp. 95-96, PDF pp. 101-102", "A two-period European option is worth 11.00. Its terminal up-up payoff is 30.00 and down-down payoff is 2.00. The risk-neutral up probability is 0.45 and the risk-free growth factor is 1.04 per period. Calculate the recombining middle-node terminal payoff implied by the expectations approach.", "Round to 2 decimal places.", 2, "currency units", "reverse_middle_payoff", {"value": 11.0, "growth": 1.04, "pi": 0.45, "Ouu": 30.0, "Odd": 2.0}, edge=True, layout="full", working_lines=24)


# 3. American options and dividends — printed pp. 97-106, PDF pp. 103-112.
add("american-node-premium", MODULES[2], "Easy", "American option - Node exercise premium", "LM2 printed pp. 97-99, PDF pp. 103-105", "At a Time-1 node, an American put has an exercise value of 18.20 and a continuation value of 16.75. Calculate the early-exercise premium at this node.", "Round to 2 decimal places.", 2, "currency units", "exercise_premium", {"exercise": 18.2, "continuation": 16.75})
add("dividend-escrow-stock", MODULES[2], "Easy", "Dividend tree - Escrowed stock value", "LM2 printed pp. 100-101, PDF pp. 106-107", "A stock is 100.00 and will pay a known 4.00 dividend in one period. The one-period risk-free growth factor is 1.02. Calculate the current stock value excluding the present value of the dividend under the escrow method.", "Round to 2 decimal places.", 2, "currency units", "escrow_stock", {"S": 100.0, "dividend": 4.0, "growth": 1.02, "periods_to_dividend": 1})
add("american-call-no-dividend", MODULES[2], "Easy", "American call - No-dividend premium", "LM2 printed pp. 97-99, PDF pp. 103-105", "A non-dividend-paying stock is 50.00, u = 1.30, d = 0.75, the call exercise price is 52.00, the risk-neutral up probability is 0.55, and the risk-free growth factor is 1.03. Calculate the two-period American call's early-exercise premium over the matching European call.", "Round to 2 decimal places.", 2, "currency units", "american_premium", {"S": 50.0, "u": 1.3, "d": 0.75, "X": 52.0, "pi": 0.55, "growth": 1.03, "kind": "call"}, edge=True)
add("american-put-value", MODULES[2], "CFA-style exam level", "American put - Two-period value", "LM2 printed pp. 97-100, PDF pp. 103-106", "A non-dividend-paying stock is 70.00, u = 1.30, d = 0.65, and a two-period American put has exercise price 75.00. The risk-neutral up probability is 0.56 and the risk-free growth factor is 1.03 per period. Calculate the American put value by testing exercise at each Time-1 node.", "Round to 2 decimal places.", 2, "currency units", "american_value", {"S": 70.0, "u": 1.3, "d": 0.65, "X": 75.0, "pi": 0.56, "growth": 1.03, "kind": "put"}, layout="full", working_lines=22)
add("american-put-premium", MODULES[2], "CFA-style exam level", "American put - Root early-exercise premium", "LM2 printed pp. 98-100, PDF pp. 104-106", "A stock is 40.00, u = 1.40, d = 0.60, and a two-period put has exercise price 44.00. The risk-neutral up probability is 0.54 and the risk-free growth factor is 1.025. Calculate the American put's root value minus the matching European put value.", "Round to 2 decimal places.", 2, "currency units", "american_premium", {"S": 40.0, "u": 1.4, "d": 0.6, "X": 44.0, "pi": 0.54, "growth": 1.025, "kind": "put"}, edge=True, layout="full", working_lines=22)
add("american-put-hedge", MODULES[2], "CFA-style exam level", "American put - Root hedge ratio", "LM2 printed pp. 98-100, PDF pp. 104-106", "A stock is 64.00, u = 1.35, d = 0.62, and a two-period American put has exercise price 70.00. The risk-neutral up probability is 0.50 and the risk-free growth factor is 1.04. After replacing any Time-1 continuation value with the larger exercise value, calculate the root hedge ratio.", "Round to 5 decimal places.", 5, "", "american_hedge", {"S": 64.0, "u": 1.35, "d": 0.62, "X": 70.0, "pi": 0.5, "growth": 1.04, "kind": "put"}, edge=True, layout="full", working_lines=22)
add("dividend-european-call", MODULES[2], "CFA-style exam level", "Dividend tree - European call", "LM2 printed pp. 100-103, PDF pp. 106-109", "A stock is 90.00 and will pay a known 3.00 dividend at Time 1. A two-period European call has exercise price 92.00, u = 1.25, d = 0.80, risk-neutral up probability 0.55, and risk-free growth factor 1.02 per period. Using the escrow method, calculate the call value.", "Round to 2 decimal places.", 2, "currency units", "dividend_european_call", {"S": 90.0, "dividend": 3.0, "periods_to_dividend": 1, "growth": 1.02, "X": 92.0, "u": 1.25, "down": 0.8, "d": 0.8, "pi": 0.55})
add("dividend-american-call", MODULES[2], "CFA-style exam level", "Dividend tree - American call", "LM2 printed pp. 100-106, PDF pp. 106-112", "A stock is 100.00 and will pay a known 5.00 dividend at Time 1. A two-period American call has exercise price 94.00, u = 1.24, d = 0.79, risk-neutral up probability 0.52, and risk-free growth factor 1.02 per period. Use the escrow tree and test exercise immediately before the dividend at both Time-1 nodes. Calculate the call value.", "Round to 2 decimal places.", 2, "currency units", "dividend_american_call", {"S": 100.0, "dividend": 5.0, "periods_to_dividend": 1, "growth": 1.02, "X": 94.0, "u": 1.24, "down": 0.79, "pi": 0.52}, edge=True, layout="full", working_lines=22)
add("american-deep-put-difference", MODULES[2], "Very difficult", "American put - Full early-exercise advantage", "LM2 printed pp. 97-106, PDF pp. 103-112", "A non-dividend-paying stock is 55.00, u = 1.42, d = 0.58, and a two-period put has exercise price 65.00. The risk-neutral up probability is 0.53 and the risk-free growth factor is 1.035. Calculate the American put value minus the European put value after testing early exercise at both Time-1 nodes.", "Round to 2 decimal places.", 2, "currency units", "american_premium", {"S": 55.0, "u": 1.42, "d": 0.58, "X": 65.0, "pi": 0.53, "growth": 1.035, "kind": "put"}, edge=True, layout="full", working_lines=24)
add("dividend-exercise-boundary", MODULES[2], "Very difficult", "American call - Dividend exercise boundary", "LM2 printed pp. 100-101, PDF pp. 106-107", "Immediately after an upcoming dividend, a stock will be 112.00. At the preceding ex-dividend decision node, an American call has continuation value 20.40 and exercise price 96.00. Calculate the dividend amount that makes immediate exercise exactly equal to continuation.", "Round to 2 decimal places.", 2, "currency units", "dividend_boundary", {"continuation": 20.4, "X": 96.0, "ex_div_stock": 112.0}, edge=True, layout="full", working_lines=22)


# 4. Interest-rate trees and multiperiod models — printed pp. 107-108, PDF pp. 113-114.
add("rate-tree-spot", MODULES[3], "Easy", "Rate tree - Spot rate from bond value", "LM2 printed pp. 106-107, PDF pp. 112-113", "A one-period zero-coupon bond paying 1.000000 is worth 0.965250. Rates are annually compounded. Calculate the one-period spot rate.", "Report as a percentage, rounded to 4 decimal places.", 4, "%", "rate_from_df", {"df": 0.96525})
add("rate-tree-terminal-call", MODULES[3], "Easy", "Rate tree - Terminal call payoff", "LM2 printed pp. 107-108, PDF pp. 113-114", "At option expiration, the one-year spot rate is 4.10%. A call on that rate has exercise rate 3.60% and notional amount 2,000,000. Calculate the cash-settled payoff.", "Round to the nearest currency unit.", 0, "currency units", "rate_payoff", {"kind": "call", "rate": 0.041, "X": 0.036, "NA": 2000000})
add("multiperiod-step-length", MODULES[3], "Easy", "Multiperiod tree - Step length", "LM2 printed p. 109, PDF p. 115", "A three-year option is represented with 12 equal time steps. Calculate the length of each step in years.", "Round to 3 decimal places.", 3, "years", "step_length", {"T": 3.0, "n": 12})
add("rate-tree-up-node-call", MODULES[3], "CFA-style exam level", "Rate tree - Up-node call value", "LM2 printed pp. 107-108, PDF pp. 113-114", "At a Time-1 up node, a rate call's terminal payoffs are 0.0080 and 0.0015 per unit notional. The risk-neutral up probability is 50%, and the node-specific one-period discount factor is 0.9620. Calculate the call value per unit notional at this node.", "Round to 6 decimal places.", 6, "", "rate_node", {"df": 0.962, "pi": 0.5, "Ou": 0.008, "Od": 0.0015})
add("rate-tree-down-node-put", MODULES[3], "CFA-style exam level", "Rate tree - Down-node put value", "LM2 printed pp. 107-108, PDF pp. 113-114", "At a Time-1 down node, a rate put's terminal payoffs are 0.0010 and 0.0090 per unit notional. The risk-neutral up probability is 50%, and the node-specific discount factor is 0.9750. Calculate the put value per unit notional at this node.", "Round to 6 decimal places.", 6, "", "rate_node", {"df": 0.975, "pi": 0.5, "Ou": 0.001, "Od": 0.009})
add("rate-tree-full-call", MODULES[3], "CFA-style exam level", "Rate tree - Two-period call value", "LM2 printed pp. 107-109, PDF pp. 113-115", "A two-period European call on a one-year spot rate has exercise rate 3.20%. Terminal rates are 4.30%, 3.35%, and 2.40%. The Time-1 up- and down-node discount factors are 0.9600 and 0.9740; the Time-0 discount factor is 0.9680. The risk-neutral up probability is 50%, and notional is 3,000,000. Calculate the call value.", "Round to the nearest currency unit.", 0, "currency units", "rate_tree", {"kind": "call", "X": 0.032, "rates2": [0.043, 0.0335, 0.024], "dfs1": [0.96, 0.974], "df0": 0.968, "pi": 0.5, "NA": 3000000}, layout="full", working_lines=20)
add("rate-tree-full-put", MODULES[3], "CFA-style exam level", "Rate tree - Two-period put value", "LM2 printed pp. 107-109, PDF pp. 113-115", "A two-period European put on a one-year spot rate has exercise rate 3.50%. Terminal rates are 4.60%, 3.40%, and 2.30%. The Time-1 up- and down-node discount factors are 0.9580 and 0.9760; the Time-0 discount factor is 0.9690. The risk-neutral up probability is 50%, and notional is 4,000,000. Calculate the put value.", "Round to the nearest currency unit.", 0, "currency units", "rate_tree", {"kind": "put", "X": 0.035, "rates2": [0.046, 0.034, 0.023], "dfs1": [0.958, 0.976], "df0": 0.969, "pi": 0.5, "NA": 4000000}, layout="full", working_lines=20)
add("rate-tree-notional-scale", MODULES[3], "CFA-style exam level", "Rate tree - Notional-scaled option value", "LM2 printed pp. 107-109, PDF pp. 113-115", "A two-period rate call has exercise rate 2.90%, terminal rates 3.90%, 3.00%, and 2.10%, Time-1 discount factors 0.9630 and 0.9780, Time-0 discount factor 0.9720, and a 50% risk-neutral up probability. The notional is 8,000,000. Calculate the current call value.", "Round to the nearest currency unit.", 0, "currency units", "rate_tree", {"kind": "call", "X": 0.029, "rates2": [0.039, 0.03, 0.021], "dfs1": [0.963, 0.978], "df0": 0.972, "pi": 0.5, "NA": 8000000}, layout="full", working_lines=20)
add("rate-tree-target-notional", MODULES[3], "Very difficult", "Rate tree - Target-value notional", "LM2 printed pp. 107-109, PDF pp. 113-115", "A two-period rate put has exercise rate 3.75%, terminal rates 4.80%, 3.55%, and 2.45%, Time-1 discount factors 0.9560 and 0.9750, Time-0 discount factor 0.9670, and a 50% risk-neutral up probability. Calculate the notional amount that gives the put a current value of exactly 25,000.", "Round to the nearest currency unit.", 0, "currency units", "rate_target_notional", {"kind": "put", "X": 0.0375, "rates2": [0.048, 0.0355, 0.0245], "dfs1": [0.956, 0.975], "df0": 0.967, "pi": 0.5, "target": 25000}, edge=True, layout="full", working_lines=24)
add("rate-tree-uniform-error", MODULES[3], "Very difficult", "Rate tree - Uniform-discounting error", "LM2 printed pp. 107-109, PDF pp. 113-115", "A two-period rate call has exercise rate 3.10%, terminal rates 4.50%, 3.30%, and 2.20%, Time-1 up- and down-node discount factors 0.9550 and 0.9800, Time-0 discount factor 0.9700, 50% risk-neutral up probability, and notional 10,000,000. Calculate the absolute valuation error if 0.9675, the average Time-1 discount factor, is incorrectly used at both Time-1 nodes.", "Round to the nearest currency unit.", 0, "currency units", "rate_uniform_error", {"kind": "call", "X": 0.031, "rates2": [0.045, 0.033, 0.022], "dfs1": [0.955, 0.98], "df0": 0.97, "pi": 0.5, "NA": 10000000, "wrong_df": 0.9675}, edge=True, layout="full", working_lines=24)


# 5. BSM assumptions and components — printed pp. 109-116, PDF pp. 115-122.
add("bsm-continuous-discount", MODULES[4], "Easy", "BSM - Continuous discount factor", "LM2 printed pp. 112-114, PDF pp. 118-120", "The continuously compounded risk-free rate is 4.00% and time to expiration is 1.5 years. Calculate the BSM discount factor.", "Round to 6 decimal places.", 6, "", "continuous_df", {"r": 0.04, "T": 1.5})
add("bsm-normal-symmetry", MODULES[4], "Easy", "BSM - Normal symmetry", "LM2 printed p. 113, PDF p. 119", "For an option, N(d1) is 0.6840. Using standard-normal symmetry, calculate N(-d1).", "Round to 4 decimal places.", 4, "", "normal_symmetry", {"Npos": 0.684})
add("bsm-call-components", MODULES[4], "Easy", "BSM - Call component difference", "LM2 printed pp. 113-115, PDF pp. 119-121", "A BSM call has a stock component of 71.80 and a bond component of 58.25. Calculate the call value.", "Round to 2 decimal places.", 2, "currency units", "component_difference", {"asset_component": 71.8, "bond_component": 58.25})
add("bsm-calculate-d1", MODULES[4], "CFA-style exam level", "BSM - Calculate d1", "LM2 printed pp. 112-113, PDF pp. 118-119", "A non-dividend-paying stock is 105.00, the exercise price is 100.00, the continuously compounded risk-free rate is 3.00%, volatility is 25.00%, and time to expiration is 0.75 years. Calculate d1.", "Round to 4 decimal places.", 4, "", "d1", {"S": 105.0, "X": 100.0, "r": 0.03, "sigma": 0.25, "T": 0.75})
add("bsm-call-value", MODULES[4], "CFA-style exam level", "BSM - European call value", "LM2 printed pp. 112-114, PDF pp. 118-120", "A non-dividend-paying stock is 95.00, the exercise price is 100.00, the continuously compounded risk-free rate is 2.50%, and time to expiration is 0.50 years. For the stated volatility, N(d1) = 0.4920 and N(d2) = 0.4210. Calculate the European call value.", "Round to 2 decimal places.", 2, "currency units", "bsm_call", {"S": 95.0, "X": 100.0, "r": 0.025, "T": 0.5, "N1": 0.492, "N2": 0.421})
add("bsm-put-value", MODULES[4], "CFA-style exam level", "BSM - European put value", "LM2 printed pp. 112-114, PDF pp. 118-120", "A non-dividend-paying stock is 110.00, the exercise price is 108.00, the continuously compounded risk-free rate is 3.50%, and time to expiration is 1.00 year. For the stated volatility, N(d1) = 0.6380 and N(d2) = 0.5500. Calculate the European put value.", "Round to 2 decimal places.", 2, "currency units", "bsm_put", {"S": 110.0, "X": 108.0, "r": 0.035, "T": 1.0, "N1": 0.638, "N2": 0.55})
add("bsm-replicating-shares", MODULES[4], "CFA-style exam level", "BSM - Replicating stock position", "LM2 printed pp. 114-116, PDF pp. 120-122", "A call has N(d1) = 0.6120. An investor wants to replicate 80 call contracts, each covering 100 shares. Calculate the number of underlying shares in the initial replicating position.", "Round to the nearest share.", 0, "shares", "bsm_stock_units", {"N1": 0.612, "contracts": 80, "multiplier": 100})
add("bsm-itm-quantity", MODULES[4], "CFA-style exam level", "BSM - Risk-neutral in-the-money quantity", "LM2 printed p. 116, PDF p. 122", "For a European call, N(d2) = 0.4370. A position contains 25 contracts, each covering 100 shares. Using N(d2) as the risk-neutral probability of expiring in the money, calculate the risk-neutral expected number of covered shares associated with in-the-money expiration.", "Round to the nearest share.", 0, "shares", "itm_quantity", {"N2": 0.437, "contracts": 25, "multiplier": 100})
add("bsm-market-arbitrage", MODULES[4], "Very difficult", "BSM - Replication arbitrage profit", "LM2 printed pp. 110-116, PDF pp. 116-122", "A non-dividend-paying stock is 120.00, the exercise price is 115.00, the continuously compounded risk-free rate is 3.00%, and time to expiration is 0.75 years. N(d1) = 0.6700 and N(d2) = 0.5900. The call trades for 17.40. For 40 contracts covering 100 shares each, calculate the initial arbitrage profit relative to the BSM replication value.", "Round to the nearest currency unit.", 0, "currency units", "bsm_arbitrage", {"S": 120.0, "X": 115.0, "r": 0.03, "T": 0.75, "N1": 0.67, "N2": 0.59, "market": 17.4, "contracts": 40, "multiplier": 100}, edge=True, layout="full", working_lines=22)
add("bsm-linked-put", MODULES[4], "Very difficult", "BSM - Linked call and parity put", "LM2 printed pp. 112-116, PDF pp. 118-122", "A non-dividend-paying stock is 88.00, the exercise price is 92.00, the continuously compounded risk-free rate is 2.00%, and time to expiration is 1.25 years. N(d1) = 0.5200 and N(d2) = 0.4300. First value the call with BSM, then use put-call parity. Calculate the matching European put value.", "Round to 2 decimal places.", 2, "currency units", "bsm_linked_put", {"S": 88.0, "X": 92.0, "r": 0.02, "T": 1.25, "N1": 0.52, "N2": 0.43}, layout="full", working_lines=22)


# 6. BSM equity and currency applications — printed pp. 116-120, PDF pp. 122-126.
add("carry-stock-component", MODULES[5], "Easy", "Carry BSM - Dividend-adjusted stock component", "LM2 printed pp. 116-118, PDF pp. 122-124", "A dividend-paying stock is 80.00, its continuous dividend yield is 2.00%, time to expiration is 0.50 years, and N(d1) = 0.6100. Calculate the stock component of a BSM call.", "Round to 2 decimal places.", 2, "currency units", "carry_stock_component", {"S": 80.0, "gamma": 0.02, "T": 0.5, "N1": 0.61})
add("carry-adjusted-parity", MODULES[5], "Easy", "Carry BSM - Dividend-adjusted parity", "LM2 printed pp. 116-117, PDF pp. 122-123", "A European call is 9.20, the stock is 75.00, the exercise price is 78.00, the continuous risk-free rate is 3.00%, the continuous dividend yield is 1.50%, and expiration is in one year. Calculate the matching put value using carry-adjusted put-call parity.", "Round to 2 decimal places.", 2, "currency units", "carry_parity_put", {"call": 9.2, "S": 75.0, "X": 78.0, "r": 0.03, "gamma": 0.015, "T": 1.0})
add("currency-notional-scale", MODULES[5], "Easy", "Currency option - Notional scaling", "LM2 printed pp. 119-120, PDF pp. 125-126", "A currency option is worth 0.0420 domestic-currency units per unit of foreign currency. Its foreign-currency notional is 2,500,000. Calculate the total option value in domestic currency.", "Round to the nearest currency unit.", 0, "currency units", "scale_value", {"per_unit": 0.042, "units": 2500000})
add("carry-dividend-call", MODULES[5], "CFA-style exam level", "Carry BSM - Dividend-paying call", "LM2 printed pp. 116-118, PDF pp. 122-124", "A stock is 62.00, the exercise price is 60.00, the continuous risk-free rate is 2.50%, the continuous dividend yield is 1.80%, and time to expiration is 0.75 years. N(d1) = 0.5900 and N(d2) = 0.5100. Calculate the European call value.", "Round to 2 decimal places.", 2, "currency units", "carry_call", {"S": 62.0, "X": 60.0, "r": 0.025, "gamma": 0.018, "T": 0.75, "N1": 0.59, "N2": 0.51})
add("carry-dividend-put", MODULES[5], "CFA-style exam level", "Carry BSM - Dividend-paying put", "LM2 printed pp. 116-118, PDF pp. 122-124", "A stock is 54.00, the exercise price is 57.00, the continuous risk-free rate is 3.00%, the continuous dividend yield is 2.20%, and time to expiration is 0.50 years. N(d1) = 0.4700 and N(d2) = 0.3900. Calculate the European put value.", "Round to 2 decimal places.", 2, "currency units", "carry_put", {"S": 54.0, "X": 57.0, "r": 0.03, "gamma": 0.022, "T": 0.5, "N1": 0.47, "N2": 0.39})
add("carry-replicating-units", MODULES[5], "CFA-style exam level", "Carry BSM - Dividend-adjusted stock units", "LM2 printed pp. 117-118, PDF pp. 123-124", "A dividend-paying call has N(d1) = 0.6400, continuous dividend yield 2.50%, and 0.80 years to expiration. A dealer replicates calls covering 12,000 shares. Calculate the initial number of shares required after the dividend-yield adjustment.", "Round to the nearest share.", 0, "shares", "carry_stock_units", {"gamma": 0.025, "T": 0.8, "N1": 0.64, "units": 12000})
add("currency-call", MODULES[5], "CFA-style exam level", "Currency option - Foreign-currency call", "LM2 printed pp. 119-120, PDF pp. 125-126", "The spot rate is 1.18 domestic-currency units per unit of foreign currency, and the exercise rate is 1.20. The domestic continuous risk-free rate is 3.00%, the foreign continuous risk-free rate is 1.50%, and expiration is in 0.50 years. N(d1) = 0.4600 and N(d2) = 0.4000. Calculate the call value per unit of foreign currency.", "Round to 4 decimal places.", 4, "currency units", "carry_call", {"S": 1.18, "X": 1.2, "r": 0.03, "gamma": 0.015, "T": 0.5, "N1": 0.46, "N2": 0.4})
add("currency-put", MODULES[5], "CFA-style exam level", "Currency option - Foreign-currency put", "LM2 printed pp. 119-120, PDF pp. 125-126", "The spot rate is 145.00 domestic-currency units per unit of foreign currency, and the exercise rate is 142.00. The domestic continuous risk-free rate is 0.80%, the foreign continuous risk-free rate is 2.00%, and expiration is in 0.25 years. N(d1) = 0.6100 and N(d2) = 0.5500. Calculate the put value per unit of foreign currency.", "Round to 4 decimal places.", 4, "currency units", "carry_put", {"S": 145.0, "X": 142.0, "r": 0.008, "gamma": 0.02, "T": 0.25, "N1": 0.61, "N2": 0.55})
add("currency-hedge-total", MODULES[5], "Very difficult", "Currency option - Total hedge premium", "LM2 printed pp. 119-120, PDF pp. 125-126", "An exporter buys puts on 4,000,000 units of foreign currency. The spot rate is 1.32 domestic units per foreign unit, exercise rate is 1.30, domestic continuous rate is 3.20%, foreign continuous rate is 1.20%, and expiration is in 0.75 years. N(d1) = 0.5700 and N(d2) = 0.4800. Calculate the total premium in domestic currency.", "Round to the nearest currency unit.", 0, "currency units", "currency_total", {"option_formula": "carry_put", "notional": 4000000, "S": 1.32, "X": 1.3, "r": 0.032, "gamma": 0.012, "T": 0.75, "N1": 0.57, "N2": 0.48}, layout="full", working_lines=22)
add("currency-target-notional", MODULES[5], "Very difficult", "Currency option - Target-premium notional", "LM2 printed pp. 119-120, PDF pp. 125-126", "A currency call has spot rate 0.9200 domestic units per foreign unit, exercise rate 0.9000, domestic continuous rate 2.80%, foreign continuous rate 1.00%, and 0.50 years to expiration. N(d1) = 0.6300 and N(d2) = 0.5600. Calculate the foreign-currency notional that gives a total call premium of exactly 75,000 domestic units.", "Round to the nearest currency unit.", 0, "currency units", "target_notional", {"option_formula": "carry_call", "target": 75000, "S": 0.92, "X": 0.9, "r": 0.028, "gamma": 0.01, "T": 0.5, "N1": 0.63, "N2": 0.56}, edge=True, layout="full", working_lines=22)


# 7. Black futures options — printed pp. 120-122, PDF pp. 126-128.
add("black-futures-component", MODULES[6], "Easy", "Black model - Futures component", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures price is 2,100, the continuous risk-free rate is 2.00%, time to expiration is 0.50 years, and N(d1) = 0.5400. Calculate the futures component of a Black call.", "Round to 2 decimal places.", 2, "currency units", "black_component", {"F": 2100.0, "r": 0.02, "T": 0.5, "N1": 0.54})
add("black-futures-parity", MODULES[6], "Easy", "Black model - Futures put-call difference", "LM2 printed pp. 120-121, PDF pp. 126-127", "A futures price is 985.00, exercise price is 1,000.00, continuous risk-free rate is 3.00%, and expiration is in 0.75 years. Calculate call value minus put value under futures-option put-call parity.", "Round to 2 decimal places. Use a negative sign when the put is more valuable.", 2, "currency units", "black_parity", {"F": 985.0, "X": 1000.0, "r": 0.03, "T": 0.75})
add("black-contract-scaling", MODULES[6], "Easy", "Black model - Contract multiplier", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures option is worth 18.60 index points and its contract multiplier is 250. Calculate the total value of one contract.", "Round to the nearest currency unit.", 0, "currency units", "scale_value", {"per_unit": 18.6, "units": 250})
add("black-call-value", MODULES[6], "CFA-style exam level", "Black model - Futures call", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures price is 1,850.00, exercise price is 1,840.00, continuous risk-free rate is 2.50%, and time to expiration is 0.40 years. N(d1) = 0.5900 and N(d2) = 0.5200. Calculate the European futures call value.", "Round to 2 decimal places.", 2, "currency units", "black_call", {"F": 1850.0, "X": 1840.0, "r": 0.025, "T": 0.4, "N1": 0.59, "N2": 0.52})
add("black-put-value", MODULES[6], "CFA-style exam level", "Black model - Futures put", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures price is 96.50, exercise price is 98.00, continuous risk-free rate is 3.20%, and time to expiration is 0.60 years. N(d1) = 0.4700 and N(d2) = 0.3900. Calculate the European futures put value.", "Round to 2 decimal places.", 2, "currency units", "black_put", {"F": 96.5, "X": 98.0, "r": 0.032, "T": 0.6, "N1": 0.47, "N2": 0.39})
add("black-contract-call", MODULES[6], "CFA-style exam level", "Black model - Total futures call position", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures price is 4,200, exercise price is 4,250, continuous risk-free rate is 2.00%, time to expiration is 0.25 years, N(d1) = 0.4300, and N(d2) = 0.3800. A position contains 12 call contracts with multiplier 50. Calculate its total Black-model value.", "Round to the nearest currency unit.", 0, "currency units", "black_call", {"F": 4200.0, "X": 4250.0, "r": 0.02, "T": 0.25, "N1": 0.43, "N2": 0.38, "contracts": 12, "multiplier": 50})
add("black-calculate-d1", MODULES[6], "CFA-style exam level", "Black model - Calculate d1", "LM2 printed pp. 120-121, PDF pp. 126-127", "A futures price is 112.00, exercise price is 110.00, volatility is 20.00%, and expiration is in 0.50 years. Calculate Black-model d1.", "Round to 4 decimal places.", 4, "", "d1", {"S": 112.0, "X": 110.0, "r": 0.0, "sigma": 0.2, "T": 0.5})
add("black-spot-input-error", MODULES[6], "CFA-style exam level", "Black model - Spot-versus-futures component error", "LM2 printed pp. 120-122, PDF pp. 126-128", "An index spot level is 3,950 and its futures price is 3,920. For a futures call, the continuous risk-free rate is 2.50%, time to expiration is 0.50 years, and N(d1) = 0.5700. Calculate the absolute error in the discounted underlying component from inserting the spot level instead of the futures price.", "Round to 2 decimal places.", 2, "currency units", "black_spot_error", {"F": 3920.0, "spot": 3950.0, "r": 0.025, "T": 0.5, "N1": 0.57}, edge=True)
add("black-parity-arbitrage", MODULES[6], "Very difficult", "Black model - Futures parity arbitrage", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures call is 42.00 and matching put is 37.50. The futures price is 1,525, exercise price is 1,520, continuous risk-free rate is 2.00%, and expiration is in 0.50 years. For 20 contracts with multiplier 100, calculate the initial arbitrage profit implied by the departure from futures-option put-call parity.", "Round to the nearest currency unit.", 0, "currency units", "black_parity_arbitrage", {"call": 42.0, "put": 37.5, "F": 1525.0, "X": 1520.0, "r": 0.02, "T": 0.5, "multiplier": 100, "contracts": 20}, edge=True, layout="full", working_lines=22)
add("black-target-contracts", MODULES[6], "Very difficult", "Black model - Target position contract count", "LM2 printed pp. 120-122, PDF pp. 126-128", "A futures put has futures price 78.00, exercise price 80.00, continuous risk-free rate 3.00%, expiration 0.75 years, N(d1) = 0.4600, N(d2) = 0.3700, and multiplier 1,000. Calculate the number of contracts whose Black-model value totals exactly 250,000.", "Round to 3 decimal places.", 3, "contracts", "black_target_contracts", {"kind": "put", "target": 250000, "F": 78.0, "X": 80.0, "r": 0.03, "T": 0.75, "N1": 0.46, "N2": 0.37, "multiplier": 1000}, edge=True, layout="full", working_lines=22)


# 8. Interest-rate options, caps, and floors — printed pp. 122-125, PDF pp. 128-131.
add("rate-option-accrual", MODULES[7], "Easy", "Rate option - Accrual period", "LM2 printed pp. 122-124, PDF pp. 128-130", "An underlying FRA accrues for 91 days on an ACT/360 convention. Calculate the accrual period used to scale the interest-rate option payoff.", "Round to 6 decimal places.", 6, "", "accrual", {"days": 91, "basis": 360})
add("rate-option-settlement-df", MODULES[7], "Easy", "Rate option - Settlement discount factor", "LM2 printed pp. 122-124, PDF pp. 128-130", "An interest-rate option expires in 0.50 years and its underlying deposit matures 0.25 years later. The continuous discount rate is 3.00%. Calculate the discount factor to the settlement date.", "Round to 6 decimal places.", 6, "", "settlement_df", {"texp": 0.5, "tm": 0.25, "r": 0.03})
add("rate-option-terminal-payoff", MODULES[7], "Easy", "Rate option - Call payoff at settlement", "LM2 printed pp. 122-124, PDF pp. 128-130", "At expiration, a reference rate is 4.20% and a rate call's exercise rate is 3.70%. The notional is 5,000,000 and the accrual period is 0.25. Calculate the cash payment at settlement before discounting.", "Round to the nearest currency unit.", 0, "currency units", "rate_option_payoff", {"kind": "call", "rate": 0.042, "X": 0.037, "NA": 5000000, "AP": 0.25})
add("rate-option-call", MODULES[7], "CFA-style exam level", "Rate option - Black call premium", "LM2 printed pp. 122-124, PDF pp. 128-130", "A rate call has FRA rate 3.80%, exercise rate 3.50%, option expiration 0.50 years, underlying accrual period 0.25, continuous discount rate 2.50%, and notional 20,000,000. N(d1) = 0.5900 and N(d2) = 0.5200. Calculate the premium; settlement occurs at FRA maturity.", "Round to the nearest currency unit.", 0, "currency units", "rate_black", {"kind": "call", "FRA": 0.038, "X": 0.035, "texp": 0.5, "tm": 0.25, "AP": 0.25, "r": 0.025, "NA": 20000000, "N1": 0.59, "N2": 0.52})
add("rate-option-put", MODULES[7], "CFA-style exam level", "Rate option - Black put premium", "LM2 printed pp. 122-124, PDF pp. 128-130", "A rate put has FRA rate 2.60%, exercise rate 2.90%, option expiration 0.75 years, underlying accrual period 0.50, continuous discount rate 2.20%, and notional 12,000,000. N(d1) = 0.4500 and N(d2) = 0.3700. Calculate the premium; settlement occurs at FRA maturity.", "Round to the nearest currency unit.", 0, "currency units", "rate_black", {"kind": "put", "FRA": 0.026, "X": 0.029, "texp": 0.75, "tm": 0.5, "AP": 0.5, "r": 0.022, "NA": 12000000, "N1": 0.45, "N2": 0.37})
add("cap-strip-value", MODULES[7], "CFA-style exam level", "Rate option - Cap strip value", "LM2 printed pp. 124-125, PDF pp. 130-131", "An interest-rate cap consists of four caplets whose present premiums are 18,400, 21,700, 24,300, and 20,600. Calculate the cap value.", "Round to the nearest currency unit.", 0, "currency units", "strip_sum", {"premiums": [18400, 21700, 24300, 20600]})
add("floor-strip-value", MODULES[7], "CFA-style exam level", "Rate option - Floor strip value", "LM2 printed pp. 124-125, PDF pp. 130-131", "An interest-rate floor consists of five floorlets whose present premiums are 12,800, 14,100, 15,900, 17,300, and 16,400. Calculate the floor value.", "Round to the nearest currency unit.", 0, "currency units", "strip_sum", {"premiums": [12800, 14100, 15900, 17300, 16400]})
add("rate-option-position-scale", MODULES[7], "CFA-style exam level", "Rate option - Premium notional scaling", "LM2 printed pp. 123-124, PDF pp. 129-130", "A standard-market-model rate option is worth 0.00185 per unit of notional after applying its accrual period and settlement discount. The notional is 35,000,000. Calculate the full premium.", "Round to the nearest currency unit.", 0, "currency units", "scale_value", {"per_unit": 0.00185, "units": 35000000})
add("cap-floor-swap-equivalence", MODULES[7], "Very difficult", "Rate option - Cap-floor swap value", "LM2 printed pp. 124-125, PDF pp. 130-131", "A cap and floor have the same exercise rate and payment dates. The cap value is 315,000 and the floor value is 248,000. Using long cap plus short floor equivalence, calculate the value of the corresponding receive-floating, pay-fixed swap position.", "Round to the nearest currency unit. Use a negative sign for a liability.", 0, "currency units", "cap_floor_swap", {"cap": 315000, "floor": 248000}, edge=True, layout="full", working_lines=20)
add("rate-option-timing-error", MODULES[7], "Very difficult", "Rate option - Settlement timing error", "LM2 printed pp. 122-124, PDF pp. 128-130", "A rate call has FRA rate 4.10%, exercise rate 3.80%, option expiration 0.50 years, underlying accrual period 0.50, continuous discount rate 4.00%, and notional 50,000,000. N(d1) = 0.6100 and N(d2) = 0.5400. Calculate the absolute premium error from discounting only to option expiration instead of the underlying FRA maturity.", "Round to the nearest currency unit.", 0, "currency units", "rate_timing_error", {"kind": "call", "FRA": 0.041, "X": 0.038, "texp": 0.5, "tm": 0.5, "AP": 0.5, "r": 0.04, "NA": 50000000, "N1": 0.61, "N2": 0.54}, edge=True, layout="full", working_lines=22)


# 9. Swaptions — printed pp. 126-128, PDF pp. 132-134.
add("swaption-pva", MODULES[8], "Easy", "Swaption - Annuity discount factor", "LM2 printed pp. 126-127, PDF pp. 132-133", "A forward swap has four payment-date present value factors: 0.9850, 0.9630, 0.9400, and 0.9180. Calculate the annuity discount factor PVA.", "Round to 4 decimal places.", 4, "", "pva", {"pvs": [0.985, 0.963, 0.94, 0.918]})
add("swaption-payer-component", MODULES[8], "Easy", "Swaption - Payer swap component", "LM2 printed pp. 126-127, PDF pp. 132-133", "A payer swaption has notional 10,000,000, accrual period 0.50, annuity present value factors 0.9800, 0.9500, and 0.9200, forward swap rate 3.20%, and N(d1) = 0.5800. Calculate its swap component.", "Round to the nearest currency unit.", 0, "currency units", "swaption_component", {"NA": 10000000, "AP": 0.5, "pvs": [0.98, 0.95, 0.92], "rate": 0.032, "N": 0.58})
add("swaption-receiver-component", MODULES[8], "Easy", "Swaption - Receiver bond component", "LM2 printed pp. 126-127, PDF pp. 132-133", "A receiver swaption has notional 8,000,000, accrual period 0.25, annuity present value factors 0.9900, 0.9750, 0.9580, and 0.9400, exercise rate 2.80%, and N(-d2) = 0.5600. Calculate its bond component.", "Round to the nearest currency unit.", 0, "currency units", "swaption_component", {"NA": 8000000, "AP": 0.25, "pvs": [0.99, 0.975, 0.958, 0.94], "rate": 0.028, "N": 0.56})
add("payer-swaption-value", MODULES[8], "CFA-style exam level", "Swaption - Payer premium", "LM2 printed pp. 126-128, PDF pp. 132-134", "A payer swaption has forward swap rate 3.60%, exercise rate 3.30%, semiannual accrual, notional 25,000,000, and payment-date present value factors 0.9850, 0.9620, 0.9380, and 0.9130. N(d1) = 0.6000 and N(d2) = 0.5300. Calculate the premium.", "Round to the nearest currency unit.", 0, "currency units", "swaption", {"kind": "payer", "Rfix": 0.036, "X": 0.033, "AP": 0.5, "NA": 25000000, "pvs": [0.985, 0.962, 0.938, 0.913], "N1": 0.6, "N2": 0.53})
add("receiver-swaption-value", MODULES[8], "CFA-style exam level", "Swaption - Receiver premium", "LM2 printed pp. 126-128, PDF pp. 132-134", "A receiver swaption has forward swap rate 2.40%, exercise rate 2.70%, quarterly accrual, notional 40,000,000, and payment-date present value factors 0.9920, 0.9810, 0.9690, and 0.9560. N(d1) = 0.4400 and N(d2) = 0.3700. Calculate the premium.", "Round to the nearest currency unit.", 0, "currency units", "swaption", {"kind": "receiver", "Rfix": 0.024, "X": 0.027, "AP": 0.25, "NA": 40000000, "pvs": [0.992, 0.981, 0.969, 0.956], "N1": 0.44, "N2": 0.37})
add("swaption-notional-scale", MODULES[8], "CFA-style exam level", "Swaption - Per-unit premium scaling", "LM2 printed pp. 126-127, PDF pp. 132-133", "A swaption is worth 0.00840 per unit of notional after its accrual and annuity adjustments. Its notional is 60,000,000. Calculate the total premium.", "Round to the nearest currency unit.", 0, "currency units", "scale_value", {"per_unit": 0.0084, "units": 60000000})
add("swaption-forward-parity", MODULES[8], "CFA-style exam level", "Swaption - Payer-receiver parity", "LM2 printed pp. 127-128, PDF pp. 133-134", "A forward swap rate is 3.10%, and matching payer and receiver swaptions have exercise rate 2.90%, semiannual accrual, notional 30,000,000, and annuity present value factors 0.9860, 0.9650, 0.9420, and 0.9180. Calculate payer swaption value minus receiver swaption value.", "Round to the nearest currency unit. Use a negative sign if the receiver is more valuable.", 0, "currency units", "swaption_parity", {"Rfix": 0.031, "X": 0.029, "AP": 0.5, "NA": 30000000, "pvs": [0.986, 0.965, 0.942, 0.918]})
add("callable-bond-decomposition", MODULES[8], "CFA-style exam level", "Swaption - Callable bond decomposition", "LM2 printed pp. 127-128, PDF pp. 133-134", "A straight fixed-rate bond is worth 102.80 per 100 par. The embedded call feature, represented by a receiver swaption sold by the bondholder, is worth 3.45 per 100 par. Calculate the callable bond value.", "Round to 2 decimal places.", 2, "per 100 par", "callable_bond", {"straight": 102.8, "receiver": 3.45}, edge=True)
add("swaption-full-curve-payer", MODULES[8], "Very difficult", "Swaption - Curve-based payer value", "LM2 printed pp. 126-128, PDF pp. 132-134", "A payer swaption has forward swap rate 4.00%, exercise rate 3.60%, quarterly accrual, notional 75,000,000, and six payment-date present value factors: 0.9910, 0.9790, 0.9660, 0.9520, 0.9370, and 0.9210. N(d1) = 0.6200 and N(d2) = 0.5500. First calculate PVA, then calculate the premium.", "Round to the nearest currency unit.", 0, "currency units", "swaption", {"kind": "payer", "Rfix": 0.04, "X": 0.036, "AP": 0.25, "NA": 75000000, "pvs": [0.991, 0.979, 0.966, 0.952, 0.937, 0.921], "N1": 0.62, "N2": 0.55}, layout="full", working_lines=24)
add("swaption-target-notional", MODULES[8], "Very difficult", "Swaption - Target-premium notional", "LM2 printed pp. 126-128, PDF pp. 132-134", "A receiver swaption has forward swap rate 2.50%, exercise rate 2.90%, semiannual accrual, and payment-date present value factors 0.9820, 0.9580, 0.9330, and 0.9070. N(d1) = 0.4300 and N(d2) = 0.3500. Calculate the notional amount that gives a receiver premium of exactly 1,200,000.", "Round to the nearest currency unit.", 0, "currency units", "swaption_target_notional", {"kind": "receiver", "Rfix": 0.025, "X": 0.029, "AP": 0.5, "pvs": [0.982, 0.958, 0.933, 0.907], "N1": 0.43, "N2": 0.35, "target": 1200000}, edge=True, layout="full", working_lines=24)


# 10. Greeks and implied volatility — printed pp. 129-144, PDF pp. 135-150.
add("greek-delta-change", MODULES[9], "Easy", "Delta - Small stock-price move", "LM2 printed pp. 129-131, PDF pp. 135-137", "A call delta is 0.62 and the stock rises by 1.50. Using the delta approximation, calculate the change in the call value.", "Round to 2 decimal places.", 2, "currency units", "delta_change", {"delta": 0.62, "dS": 1.5})
add("greek-theta-decay", MODULES[9], "Easy", "Theta - Calendar-time decay", "LM2 printed pp. 135-136, PDF pp. 141-142", "An option position has theta of -420 per calendar day. Holding other inputs constant, calculate the position's value change over five days.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "theta_change", {"theta_per_day": -420, "days": 5})
add("implied-volatility-spread", MODULES[9], "Easy", "Implied volatility - Quote spread", "LM2 printed pp. 138-142, PDF pp. 144-148", "Two otherwise comparable option quotes have implied volatilities of 18.40% and 16.75%. Calculate the absolute spread in basis points.", "Round to the nearest basis point.", 0, "bp", "iv_spread_bp", {"iv1": 18.4, "iv2": 16.75})
add("delta-neutral-stock", MODULES[9], "CFA-style exam level", "Delta - Stock hedge units", "LM2 printed pp. 129-132, PDF pp. 135-138", "An option portfolio has delta of +6,800. Stock is used as the hedging instrument and has delta +1 per share. Calculate the stock shares required for a delta-neutral hedge.", "Round to the nearest share. Use a negative sign for a short position.", 0, "shares", "delta_hedge", {"portfolio_delta": 6800, "hedge_delta": 1.0})
add("gamma-new-delta", MODULES[9], "CFA-style exam level", "Gamma - Updated delta approximation", "LM2 printed pp. 132-134, PDF pp. 138-140", "An option has current delta 0.48 and gamma 0.018 per currency unit of stock movement. The stock rises by 4.00. Using gamma, calculate the option's approximated new delta.", "Round to 4 decimal places.", 4, "", "gamma_new_delta", {"delta": 0.48, "gamma": 0.018, "dS": 4.0})
add("delta-gamma-price-change", MODULES[9], "CFA-style exam level", "Gamma - Delta-plus-gamma price change", "LM2 printed pp. 132-134, PDF pp. 138-140", "A call has delta 0.55 and gamma 0.024. The stock rises by 6.00. Calculate the call-value change using the delta-plus-gamma approximation.", "Round to 2 decimal places.", 2, "currency units", "delta_gamma_change", {"delta": 0.55, "gamma": 0.024, "dS": 6.0})
add("vega-position-change", MODULES[9], "CFA-style exam level", "Vega - Volatility repricing", "LM2 printed pp. 136-137, PDF pp. 142-143", "An option position has vega of 85 per one-percentage-point change in volatility for each contract. The position is long 40 contracts and implied volatility rises by 1.5 percentage points. Calculate the approximate position-value change.", "Round to the nearest currency unit.", 0, "currency units", "vega_change", {"vega_per_point": 85, "vol_points": 1.5, "contracts": 40})
add("rho-position-change", MODULES[9], "CFA-style exam level", "Rho - Interest-rate repricing", "LM2 printed pp. 137-138, PDF pp. 143-144", "A long call position has rho of 62 per one-percentage-point increase in the risk-free rate for each contract. The position contains 25 contracts and the risk-free rate rises by 0.40 percentage points. Calculate the approximate position-value change.", "Round to the nearest currency unit.", 0, "currency units", "rho_change", {"rho_per_point": 62, "rate_points": 0.4, "contracts": 25})
add("gamma-then-delta-hedge", MODULES[9], "Very difficult", "Gamma risk - Gamma then delta neutralization", "LM2 printed pp. 132-135, PDF pp. 138-141", "An option portfolio has delta +12,000 and gamma -900. A traded call used to neutralize gamma has delta 0.60 and gamma 0.15 per option. First neutralize gamma with calls, then use stock with delta +1 to restore delta neutrality. Calculate the required stock position after the call trade.", "Round to the nearest share. Use a negative sign for a short stock position.", 0, "shares", "gamma_then_delta", {"portfolio_delta": 12000, "portfolio_gamma": -900, "hedge_delta": 0.6, "hedge_gamma": 0.15}, edge=True, layout="full", working_lines=22)
add("implied-volatility-vega", MODULES[9], "Very difficult", "Implied volatility - Vega-based quote update", "LM2 printed pp. 136-142, PDF pp. 142-148", "An option is quoted at 17.00% implied volatility. Its price rises by 1.80 while all observable inputs are unchanged, and its vega is 0.45 per one-percentage-point change in volatility. Using the local vega approximation, calculate the new implied-volatility quote.", "Report as a percentage, rounded to 2 decimal places.", 2, "%", "iv_from_vega", {"initial_iv": 17.0, "price_change": 1.8, "vega_per_point": 0.45}, edge=True, layout="full", working_lines=22)


def build_spec() -> dict[str, Any]:
    questions: list[dict[str, Any]] = []
    for difficulty in DIFFICULTIES:
        questions.extend(questions_by_difficulty[difficulty])
    for question_id, question in enumerate(questions, 1):
        question["id"] = question_id

    if len(questions) != 100:
        raise AssertionError(f"expected 100 questions, found {len(questions)}")
    expected = Counter({"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2})
    per_module: dict[str, Counter[str]] = defaultdict(Counter)
    for question in questions:
        per_module[question["module"]][question["difficulty"]] += 1
    for module in MODULES:
        if per_module[module] != expected:
            raise AssertionError(f"{module} allocation {per_module[module]} != {expected}")

    coverage = [
        {
            "id": question["code"],
            "topic": f"{question['module']}: {question['title']}",
            "source_ref": question["source_ref"],
            "edge": question["audit"]["edge"],
        }
        for question in questions
    ]
    return {
        "title": "Derivatives LM2 - Numerical Workbook",
        "subtitle": "Original numerical practice | Valuation of Contingent Claims",
        "disclaimer": "Not official CFA Institute material. Questions are original and numerically validated.",
        "source": {
            "file": SOURCE,
            "module": "Learning Module 2: Valuation of Contingent Claims",
            "printed_pages": "81-155",
            "pdf_pages": "87-161",
        },
        "submodules": list(MODULES),
        "coverage": coverage,
        "questions": questions,
    }


def main() -> int:
    spec = build_spec()
    OUTPUT.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    print(f"Questions: {len(spec['questions'])}; coverage rows: {len(spec['coverage'])}")
    for module in MODULES:
        counts = Counter(q["difficulty"] for q in spec["questions"] if q["module"] == module)
        print(f"{module}: {dict(counts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
