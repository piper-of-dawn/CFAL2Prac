#!/usr/bin/env python3
"""Independently recompute and audit every answer in the Derivatives LM1 workbook."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP, getcontext
from pathlib import Path
from typing import Any


getcontext().prec = 40
ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "Pricing and Valuation of Forward Commitments - Numerical Workbook.json"
EXPECTED_MODULES = (
    "Carry Arbitrage and Generic Forwards",
    "Equity Forwards and Futures",
    "Interest Rate Forwards and Futures",
    "Fixed-Income Forwards and Futures",
    "Interest Rate Swaps",
    "Currency Swaps",
    "Equity Swaps",
)
EXPECTED_DIFFICULTY = Counter({"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2})


def d(value: Any) -> Decimal:
    return Decimal(str(value))


def power(base: Any, exponent: Any) -> Decimal:
    return (d(exponent) * d(base).ln()).exp()


def secondary(formula: str, x: dict[str, Any]) -> Decimal:
    """Second implementation, using Decimal arithmetic and alternative arrangements."""
    if formula == "forward_expiry_long_total":
        return d(x["units"]) * (d(x["ST"]) - d(x["F0"]))
    if formula == "futures_intraday_total":
        return d(x["contracts"]) * d(x["multiplier"]) * (d(x["current"]) - d(x["previous"]))
    if formula == "annual_forward":
        return d(x["S"]) * power(1 + d(x["r"]), x["T"])
    if formula == "continuous_forward":
        exponent = (d(x["r"]) + d(x.get("cc", 0)) - d(x.get("cb", 0))) * d(x["T"])
        return d(x["S"]) * exponent.exp()
    if formula == "carry_profit_total":
        fair = d(x["S"]) * power(1 + d(x["r"]), x["T"])
        return d(x["units"]) * (d(x["market"]) - fair)
    if formula == "reverse_carry_profit_total":
        fair = d(x["S"]) * power(1 + d(x["r"]), x["T"])
        return d(x["units"]) * (fair - d(x["market"]))
    if formula == "forward_value_difference_total":
        maturity_cash_flow = d(x["units"]) * (d(x["Ft"]) - d(x["F0"]))
        return maturity_cash_flow / power(1 + d(x["r"]), x["remaining"])
    if formula == "forward_with_pv_carry":
        adjusted_spot = d(x["S"]) + d(x["CC0"]) - d(x["CB0"])
        return adjusted_spot * power(1 + d(x["r"]), x["T"])
    if formula == "interim_carry_value_total":
        discount = power(1 + d(x["r"]), x["remaining"])
        value_per_unit = d(x["St"]) + d(x["CCt"]) - d(x["CBt"]) - d(x["F0"]) / discount
        return value_per_unit * d(x["units"])
    if formula == "solve_carry_benefit_yield_pct":
        net_carry = (d(x["F"]) / d(x["S"])).ln() / d(x["T"])
        return (d(x["r"]) + d(x["cc"]) - net_carry) * 100
    if formula == "discrete_dividend_forward":
        result = d(x["S"]) * power(1 + d(x["r"]), x["T"])
        for amount, paid_at in x["dividends"]:
            result -= d(amount) * power(1 + d(x["r"]), d(x["T"]) - d(paid_at))
        return result
    if formula == "zero":
        return Decimal(0)
    if formula == "equity_forward_spot_value_total":
        value_per_share = d(x["St"]) - d(x["F0"]) / power(1 + d(x["r"]), x["remaining"])
        return value_per_share * d(x["units"])
    if formula == "short_forward_dividend_total":
        pv_delivery = d(x["F0"]) / power(1 + d(x["r"]), x["remaining"])
        pv_dividends = sum(
            (d(amount) / power(1 + d(x["r"]), paid_in) for amount, paid_in in x["dividends"]),
            Decimal(0),
        )
        return (pv_delivery - d(x["St"]) + pv_dividends) * d(x["units"])
    if formula == "spot_from_continuous_forward":
        return d(x["F"]) * (-(d(x["r"]) - d(x["q"])) * d(x["T"])).exp()
    if formula == "yield_from_continuous_forward_pct":
        return (d(x["r"]) - (d(x["F"]) / d(x["S"])).ln() / d(x["T"])) * 100
    if formula == "spot_for_target_short_value":
        pv_delivery = d(x["F0"]) / power(1 + d(x["r"]), x["remaining"])
        pv_dividends = sum(
            (d(amount) / power(1 + d(x["r"]), paid_in) for amount, paid_in in x["dividends"]),
            Decimal(0),
        )
        return pv_delivery + pv_dividends - d(x["target"]) / d(x["units"])
    if formula == "deposit_interest":
        return d(x["NA"]) * d(x["L"]) * d(x["days"]) / 360
    if formula == "fra_underlying_days":
        return (d(x["end_month"]) - d(x["start_month"])) * 30
    if formula == "fra_count":
        n = d(x["spot_maturities"])
        return n * (n - 1) / 2
    if formula == "fra_rate_pct":
        long_growth = 1 + d(x["LT"]) * d(x["T"])
        short_growth = 1 + d(x["Lh"]) * d(x["h"])
        return ((long_growth / short_growth - 1) / d(x["m"])) * 100
    if formula == "fra_long_settlement":
        arrears_payoff = d(x["NA"]) * (d(x["Lm"]) - d(x["FRA0"])) * d(x["m"])
        return arrears_payoff / (1 + d(x["D"]) * d(x["m"]))
    if formula == "fra_short_settlement":
        arrears_payoff = d(x["NA"]) * (d(x["FRA0"]) - d(x["Lm"])) * d(x["m"])
        return arrears_payoff / (1 + d(x["D"]) * d(x["m"]))
    if formula == "fra_long_value":
        certain_t_cash_flow = d(x["NA"]) * (d(x["FRAg"]) - d(x["FRA0"])) * d(x["m"])
        return certain_t_cash_flow / (1 + d(x["D"]) * d(x["discount_time"]))
    if formula == "fra_long_value_from_spots":
        long_growth = 1 + d(x["LT"]) * d(x["T"])
        short_growth = 1 + d(x["Lh"]) * d(x["h"])
        new_fra = (long_growth / short_growth - 1) / d(x["m"])
        certain_t_cash_flow = d(x["NA"]) * (new_fra - d(x["FRA0"])) * d(x["m"])
        return certain_t_cash_flow / (1 + d(x["D"]) * d(x["discount_time"]))
    if formula == "long_spot_from_fra_pct":
        terminal_growth = (1 + d(x["Lh"]) * d(x["h"])) * (1 + d(x["FRA"]) * d(x["m"]))
        return ((terminal_growth - 1) / d(x["T"])) * 100
    if formula == "fra_notional_for_target":
        discounted_spread = (d(x["Lm"]) - d(x["FRA0"])) * d(x["m"]) / (1 + d(x["D"]) * d(x["m"]))
        return d(x["target"]) / discounted_spread
    if formula == "accrued_interest":
        periodic_coupon = d(x["annual_coupon_amount"]) / d(x["payments_per_year"])
        return periodic_coupon * d(x["NAD"]) / d(x["NTD"])
    if formula == "dirty_price":
        return d(x["clean"]) + d(x["AI"])
    if formula == "adjusted_futures_price":
        return d(x["Q"]) * d(x["CF"])
    if formula == "equilibrium_quoted_bond_futures":
        adjusted = (d(x["B0"]) + d(x["AI0"])) * power(1 + d(x["r"]), x["T"])
        return (adjusted - d(x["AIT"]) - d(x["FVCI"])) / d(x["CF"])
    if formula == "equilibrium_quoted_bond_futures_coupon":
        coupon_at_delivery = d(x["coupon"]) * power(1 + d(x["r"]), d(x["T"]) - d(x["coupon_time"]))
        full_bond_at_delivery = (d(x["B0"]) + d(x["AI0"])) * power(1 + d(x["r"]), x["T"])
        return (full_bond_at_delivery - d(x["AIT"]) - coupon_at_delivery) / d(x["CF"])
    if formula == "bond_forward_position_value":
        maturity_difference = d(x["Ft"]) - d(x["F0"])
        pv_per_100 = maturity_difference / power(1 + d(x["r"]), x["remaining"])
        return pv_per_100 * d(x["notional_per_contract"]) * d(x["contracts"]) / 100
    if formula in {"bond_arbitrage_profit_at_expiry", "bond_arbitrage_profit_pv"}:
        invoice = d(x["Q"]) * d(x["CF"]) + d(x["AIT"])
        carried_bond = (d(x["B0"]) + d(x["AI0"]) - d(x["PVCI"])) * power(1 + d(x["r"]), x["T"])
        expiry_profit = invoice - carried_bond
        if formula.endswith("_pv"):
            return expiry_profit / power(1 + d(x["r"]), x["T"])
        return expiry_profit
    if formula == "ctd_net_delivery_cost":
        costs = [d(candidate["clean"]) - d(x["Q"]) * d(candidate["CF"]) for candidate in x["candidates"]]
        return min(costs)
    if formula == "solve_conversion_factor":
        invoice_ex_ai = (d(x["B0"]) + d(x["AI0"])) * power(1 + d(x["r"]), x["T"])
        invoice_ex_ai -= d(x["AIT"]) + d(x["FVCI"])
        return invoice_ex_ai / d(x["Q"])
    if formula == "swap_net_receive_fixed":
        return d(x["NA"]) * d(x["AP"]) * (d(x["rfix"]) - d(x["rfloat"]))
    if formula == "simple_pv_factor":
        return 1 / (1 + d(x["spot"]) * d(x["time"]))
    if formula == "synthetic_floating_cashflow":
        return -(d(x["NA"]) * d(x["AP"]) * d(x["rfloat"]))
    if formula == "swap_rate_pct":
        annuity = sum((d(value) for value in x["pv"]), Decimal(0)) * d(x["AP"])
        return (1 - d(x["pv"][-1])) / annuity * 100
    if formula == "fixed_bond_value_per_par":
        return d(x["coupon"]) * sum((d(value) for value in x["pv"]), Decimal(0)) + d(x["pv"][-1])
    if formula in {"receive_fixed_swap_value", "pay_fixed_swap_value"}:
        annuity = d(x["AP"]) * sum((d(value) for value in x["pv"]), Decimal(0))
        spread = d(x["r0"]) - d(x["rt"])
        if formula == "pay_fixed_swap_value":
            spread = -spread
        return d(x["NA"]) * spread * annuity
    if formula == "solve_current_swap_rate_pct":
        annuity_notional = d(x["NA"]) * d(x["AP"]) * sum((d(value) for value in x["pv"]), Decimal(0))
        return (d(x["r0"]) - d(x["target"]) / annuity_notional) * 100
    if formula == "swap_value_bond_replication":
        fixed_value = d(x["coupon"]) * sum((d(value) for value in x["pv"]), Decimal(0)) + d(x["pv"][-1])
        return d(x["NA"]) * (fixed_value - d(x["floating_bond_value"]))
    if formula == "currency_notional":
        return d(x["NAa"]) / d(x["S"])
    if formula == "currency_swap_value_from_bonds":
        return d(x["Va"]) - d(x["S"]) * d(x["Vb"])
    if formula == "currency_final_leg_payment":
        return d(x["NAb"]) + d(x["NAb"]) * d(x["AP"]) * d(x["rfix"])
    if formula == "currency_swap_opposite_value_b":
        receive_a_value = d(x["Va"]) - d(x["S"]) * d(x["Vb"])
        return -receive_a_value / d(x["S"])
    if formula == "currency_periodic_payment":
        return d(x["NA"]) * d(x["AP"]) * d(x["rfix"])
    if formula in {"currency_swap_full_value", "currency_break_even_spot"}:
        va_unit = d(x["AP"]) * d(x["ra"]) * sum((d(v) for v in x["pva"]), Decimal(0)) + d(x["pva"][-1])
        vb_unit = d(x["AP"]) * d(x["rb"]) * sum((d(v) for v in x["pvb"]), Decimal(0)) + d(x["pvb"][-1])
        va = d(x["NAa"]) * va_unit
        vb = d(x["NAb"]) * vb_unit
        if formula == "currency_break_even_spot":
            return va / vb
        return va - d(x["S"]) * vb
    if formula == "equity_receive_pay_fixed":
        return d(x["NA"]) * (d(x["equity_return"]) - d(x["AP"]) * d(x["rfix"]))
    if formula == "equity_for_equity":
        return d(x["NA"]) * (d(x["return_a"]) - d(x["return_b"]))
    if formula == "equity_receive_pay_floating":
        return d(x["NA"]) * (d(x["equity_return"]) - d(x["AP"]) * d(x["rfloat"]))
    if formula == "equity_total_return_pay_fixed":
        total_return = (d(x["St"]) - d(x["Sprev"]) + d(x["dividend"])) / d(x["Sprev"])
        return d(x["NA"]) * (total_return - d(x["AP"]) * d(x["rfix"]))
    if formula == "equity_swap_value":
        marked_equity = d(x["St"]) / d(x["Sprev"]) * d(x["NAE"])
        return d(x["VFIX"]) - marked_equity - d(x["pv_par_difference"])
    if formula == "equity_break_even_level":
        available_fixed_value = d(x["VFIX"]) - d(x["pv_par_difference"])
        return d(x["Sprev"]) * available_fixed_value / d(x["NAE"])
    if formula == "equity_break_even_from_pv":
        pv_sum = sum((d(v) for v in x["pv"]), Decimal(0))
        vfix = d(x["NAE"]) * d(x["rfix"]) * d(x["AP"]) * pv_sum + d(x["par"]) * d(x["pv"][-1])
        pv_difference = (d(x["par"]) - d(x["NAE"])) * d(x["pv"][-1])
        return d(x["Sprev"]) * (vfix - pv_difference) / d(x["NAE"])
    raise KeyError(f"unknown formula: {formula}")


def quantized(value: Decimal, decimals: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def inverse_check(question: dict[str, Any], computed: Decimal) -> None:
    x = question["audit"]["inputs"]
    formula = question["audit"]["formula"]
    tolerance = Decimal("0.00000001")
    if formula == "solve_carry_benefit_yield_pct":
        q = computed / 100
        reconstructed = d(x["S"]) * ((d(x["r"]) + d(x["cc"]) - q) * d(x["T"])).exp()
        assert abs(reconstructed - d(x["F"])) < tolerance
    elif formula == "yield_from_continuous_forward_pct":
        q = computed / 100
        reconstructed = d(x["S"]) * ((d(x["r"]) - q) * d(x["T"])).exp()
        assert abs(reconstructed - d(x["F"])) < tolerance
    elif formula == "spot_for_target_short_value":
        pv_dividends = sum((d(a) / power(1 + d(x["r"]), t) for a, t in x["dividends"]), Decimal(0))
        value = (d(x["F0"]) / power(1 + d(x["r"]), x["remaining"]) - computed + pv_dividends) * d(x["units"])
        assert abs(value - d(x["target"])) < tolerance
    elif formula == "long_spot_from_fra_pct":
        left = 1 + (computed / 100) * d(x["T"])
        right = (1 + d(x["Lh"]) * d(x["h"])) * (1 + d(x["FRA"]) * d(x["m"]))
        assert abs(left - right) < tolerance
    elif formula == "fra_notional_for_target":
        settlement = computed * (d(x["Lm"]) - d(x["FRA0"])) * d(x["m"]) / (1 + d(x["D"]) * d(x["m"]))
        assert abs(settlement - d(x["target"])) < tolerance
    elif formula == "solve_conversion_factor":
        reconstructed_q = ((d(x["B0"]) + d(x["AI0"])) * power(1 + d(x["r"]), x["T"]) - d(x["AIT"]) - d(x["FVCI"])) / computed
        assert abs(reconstructed_q - d(x["Q"])) < tolerance
    elif formula == "solve_current_swap_rate_pct":
        current_rate = computed / 100
        value = d(x["NA"]) * d(x["AP"]) * (d(x["r0"]) - current_rate) * sum((d(v) for v in x["pv"]), Decimal(0))
        assert abs(value - d(x["target"])) < tolerance
    elif formula == "currency_break_even_spot":
        check_inputs = dict(x)
        check_inputs["S"] = computed
        check_inputs["formula"] = "currency_swap_full_value"
        value = secondary("currency_swap_full_value", check_inputs)
        assert abs(value) < Decimal("0.01")
    elif formula == "equity_break_even_from_pv":
        pv_sum = sum((d(v) for v in x["pv"]), Decimal(0))
        vfix = d(x["NAE"]) * d(x["rfix"]) * d(x["AP"]) * pv_sum + d(x["par"]) * d(x["pv"][-1])
        pv_difference = (d(x["par"]) - d(x["NAE"])) * d(x["pv"][-1])
        value = vfix - (computed / d(x["Sprev"])) * d(x["NAE"]) - pv_difference
        assert abs(value) < Decimal("0.01")


def main() -> int:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    questions = spec["questions"]
    assert len(questions) == 70
    assert tuple(spec["submodules"]) == EXPECTED_MODULES
    assert [question["id"] for question in questions] == list(range(1, 71))
    assert len(spec["coverage"]) == 70
    assert len({row["id"] for row in spec["coverage"]}) == 70
    assert {row["id"] for row in spec["coverage"]} == {question["code"] for question in questions}

    per_module: dict[str, Counter[str]] = defaultdict(Counter)
    checked = 0
    for question in questions:
        per_module[question["module"]][question["difficulty"]] += 1
        assert re.search(r"\b(?:calculate|at what|how many)\b", question["stem"], re.I), question["code"]
        assert not re.search(r"\b(?:trial|guess|iterate|solver|optimization|simulation)\b", question["stem"], re.I)
        formula = question["audit"]["formula"]
        computed = secondary(formula, question["audit"]["inputs"])
        decimals = question["answer"]["decimals"]
        stored = d(question["answer"]["value"])
        if quantized(computed, decimals) != quantized(stored, decimals):
            raise AssertionError(
                f"{question['id']} {question['code']}: stored {stored} != independently computed {computed}"
            )
        primary_result = d(question["verification"]["computed"])
        full_precision_tolerance = max(Decimal("1e-8"), abs(computed) * Decimal("1e-12"))
        if abs(computed - primary_result) > full_precision_tolerance:
            raise AssertionError(
                f"{question['id']} {question['code']}: primary {primary_result} != secondary {computed}"
            )
        if question["difficulty"] == "Very difficult":
            inverse_check(question, computed)
        checked += 1
        print(f"PASS Q{question['id']:02d} {question['code']}: {quantized(computed, decimals)}")

    for module in EXPECTED_MODULES:
        assert per_module[module] == EXPECTED_DIFFICULTY, (module, per_module[module])
    assert Counter(question["difficulty"] for question in questions) == Counter(
        {"Easy": 21, "CFA-style exam level": 35, "Very difficult": 14}
    )
    print(f"Verified {checked} of {len(questions)} answers independently.")
    print("All seven submodules have exactly 3 Easy, 5 CFA-style, and 2 Very difficult questions.")
    print("All 14 Very difficult questions passed inverse or reconstruction checks where applicable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
