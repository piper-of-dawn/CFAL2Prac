#!/usr/bin/env python3
"""Build the audited specification for the Derivatives LM1 numerical workbook."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "Pricing and Valuation of Forward Commitments - Numerical Workbook.json"
SOURCE = "PDF/CFAOfficial/CFA L2 B7 DERIVATIVES.pdf"

MODULES = (
    "Carry Arbitrage and Generic Forwards",
    "Equity Forwards and Futures",
    "Interest Rate Forwards and Futures",
    "Fixed-Income Forwards and Futures",
    "Interest Rate Swaps",
    "Currency Swaps",
    "Equity Swaps",
)
DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
questions_by_difficulty: dict[str, list[dict[str, Any]]] = {difficulty: [] for difficulty in DIFFICULTIES}


def half_up(value: float, decimals: int) -> float:
    quantum = Decimal(1).scaleb(-decimals)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def primary(formula: str, x: dict[str, Any]) -> float:
    """Primary calculations used to generate stored answers."""
    if formula == "forward_expiry_long_total":
        return (x["ST"] - x["F0"]) * x["units"]
    if formula == "futures_intraday_total":
        return x["contracts"] * x["multiplier"] * (x["current"] - x["previous"])
    if formula == "annual_forward":
        return x["S"] * (1 + x["r"]) ** x["T"]
    if formula == "continuous_forward":
        return x["S"] * math.exp((x["r"] + x.get("cc", 0) - x.get("cb", 0)) * x["T"])
    if formula == "carry_profit_total":
        return (x["market"] - x["S"] * (1 + x["r"]) ** x["T"]) * x["units"]
    if formula == "reverse_carry_profit_total":
        return (x["S"] * (1 + x["r"]) ** x["T"] - x["market"]) * x["units"]
    if formula == "forward_value_difference_total":
        return (x["Ft"] - x["F0"]) / (1 + x["r"]) ** x["remaining"] * x["units"]
    if formula == "forward_with_pv_carry":
        return (x["S"] + x["CC0"] - x["CB0"]) * (1 + x["r"]) ** x["T"]
    if formula == "interim_carry_value_total":
        fair = (x["St"] + x["CCt"] - x["CBt"]) * (1 + x["r"]) ** x["remaining"]
        return (fair - x["F0"]) / (1 + x["r"]) ** x["remaining"] * x["units"]
    if formula == "solve_carry_benefit_yield_pct":
        return (x["r"] + x["cc"] - math.log(x["F"] / x["S"]) / x["T"]) * 100
    if formula == "discrete_dividend_forward":
        future_dividends = sum(
            amount * (1 + x["r"]) ** (x["T"] - paid_at)
            for amount, paid_at in x["dividends"]
        )
        return x["S"] * (1 + x["r"]) ** x["T"] - future_dividends
    if formula == "zero":
        return 0.0
    if formula == "equity_forward_spot_value_total":
        return (x["St"] - x["F0"] / (1 + x["r"]) ** x["remaining"]) * x["units"]
    if formula == "short_forward_dividend_total":
        fair = x["St"] * (1 + x["r"]) ** x["remaining"] - sum(
            amount * (1 + x["r"]) ** (x["remaining"] - paid_in)
            for amount, paid_in in x["dividends"]
        )
        return (x["F0"] - fair) / (1 + x["r"]) ** x["remaining"] * x["units"]
    if formula == "spot_from_continuous_forward":
        return x["F"] * math.exp(-(x["r"] - x["q"]) * x["T"])
    if formula == "yield_from_continuous_forward_pct":
        return (x["r"] - math.log(x["F"] / x["S"]) / x["T"]) * 100
    if formula == "spot_for_target_short_value":
        pv_dividends = sum(amount / (1 + x["r"]) ** paid_in for amount, paid_in in x["dividends"])
        return x["F0"] / (1 + x["r"]) ** x["remaining"] + pv_dividends - x["target"] / x["units"]
    if formula == "deposit_interest":
        return x["NA"] * x["L"] * x["days"] / 360
    if formula == "fra_underlying_days":
        return (x["end_month"] - x["start_month"]) * 30
    if formula == "fra_count":
        return x["spot_maturities"] * (x["spot_maturities"] - 1) / 2
    if formula == "fra_rate_pct":
        return ((1 + x["LT"] * x["T"]) / (1 + x["Lh"] * x["h"]) - 1) / x["m"] * 100
    if formula == "fra_long_settlement":
        return x["NA"] * (x["Lm"] - x["FRA0"]) * x["m"] / (1 + x["D"] * x["m"])
    if formula == "fra_short_settlement":
        return x["NA"] * (x["FRA0"] - x["Lm"]) * x["m"] / (1 + x["D"] * x["m"])
    if formula == "fra_long_value":
        return x["NA"] * (x["FRAg"] - x["FRA0"]) * x["m"] / (1 + x["D"] * x["discount_time"])
    if formula == "fra_long_value_from_spots":
        frag = ((1 + x["LT"] * x["T"]) / (1 + x["Lh"] * x["h"]) - 1) / x["m"]
        return x["NA"] * (frag - x["FRA0"]) * x["m"] / (1 + x["D"] * x["discount_time"])
    if formula == "long_spot_from_fra_pct":
        return (((1 + x["Lh"] * x["h"]) * (1 + x["FRA"] * x["m"]) - 1) / x["T"]) * 100
    if formula == "fra_notional_for_target":
        return x["target"] * (1 + x["D"] * x["m"]) / ((x["Lm"] - x["FRA0"]) * x["m"])
    if formula == "accrued_interest":
        return x["NAD"] / x["NTD"] * (x["annual_coupon_amount"] / x["payments_per_year"])
    if formula == "dirty_price":
        return x["clean"] + x["AI"]
    if formula == "adjusted_futures_price":
        return x["Q"] * x["CF"]
    if formula == "equilibrium_quoted_bond_futures":
        return ((x["B0"] + x["AI0"]) * (1 + x["r"]) ** x["T"] - x["AIT"] - x["FVCI"]) / x["CF"]
    if formula == "equilibrium_quoted_bond_futures_coupon":
        fvci = x["coupon"] * (1 + x["r"]) ** (x["T"] - x["coupon_time"])
        return ((x["B0"] + x["AI0"]) * (1 + x["r"]) ** x["T"] - x["AIT"] - fvci) / x["CF"]
    if formula == "bond_forward_position_value":
        per_100 = (x["Ft"] - x["F0"]) / (1 + x["r"]) ** x["remaining"]
        return per_100 / 100 * x["notional_per_contract"] * x["contracts"]
    if formula == "bond_arbitrage_profit_at_expiry":
        market_invoice = x["Q"] * x["CF"] + x["AIT"]
        carry_cost = (x["B0"] + x["AI0"] - x["PVCI"]) * (1 + x["r"]) ** x["T"]
        return market_invoice - carry_cost
    if formula == "bond_arbitrage_profit_pv":
        profit_t = primary("bond_arbitrage_profit_at_expiry", x)
        return profit_t / (1 + x["r"]) ** x["T"]
    if formula == "ctd_net_delivery_cost":
        return min(candidate["clean"] - x["Q"] * candidate["CF"] for candidate in x["candidates"])
    if formula == "solve_conversion_factor":
        fair_adjusted = (x["B0"] + x["AI0"]) * (1 + x["r"]) ** x["T"] - x["AIT"] - x["FVCI"]
        return fair_adjusted / x["Q"]
    if formula == "swap_net_receive_fixed":
        return x["NA"] * x["AP"] * (x["rfix"] - x["rfloat"])
    if formula == "simple_pv_factor":
        return 1 / (1 + x["spot"] * x["time"])
    if formula == "synthetic_floating_cashflow":
        return -x["NA"] * x["AP"] * x["rfloat"]
    if formula == "swap_rate_pct":
        return (1 - x["pv"][-1]) / (x["AP"] * sum(x["pv"])) * 100
    if formula == "fixed_bond_value_per_par":
        return x["coupon"] * sum(x["pv"]) + x["pv"][-1]
    if formula == "receive_fixed_swap_value":
        return x["NA"] * x["AP"] * (x["r0"] - x["rt"]) * sum(x["pv"])
    if formula == "pay_fixed_swap_value":
        return x["NA"] * x["AP"] * (x["rt"] - x["r0"]) * sum(x["pv"])
    if formula == "solve_current_swap_rate_pct":
        return (x["r0"] - x["target"] / (x["NA"] * x["AP"] * sum(x["pv"]))) * 100
    if formula == "swap_value_bond_replication":
        fixed_bond = x["coupon"] * sum(x["pv"]) + x["pv"][-1]
        return x["NA"] * (fixed_bond - x["floating_bond_value"])
    if formula == "currency_notional":
        return x["NAa"] / x["S"]
    if formula == "currency_swap_value_from_bonds":
        return x["Va"] - x["S"] * x["Vb"]
    if formula == "currency_final_leg_payment":
        return x["NAb"] * (1 + x["AP"] * x["rfix"])
    if formula == "currency_swap_opposite_value_b":
        return -(x["Va"] - x["S"] * x["Vb"]) / x["S"]
    if formula == "currency_periodic_payment":
        return x["NA"] * x["AP"] * x["rfix"]
    if formula == "currency_swap_full_value":
        va = x["NAa"] * (x["AP"] * x["ra"] * sum(x["pva"]) + x["pva"][-1])
        vb = x["NAb"] * (x["AP"] * x["rb"] * sum(x["pvb"]) + x["pvb"][-1])
        return va - x["S"] * vb
    if formula == "currency_break_even_spot":
        va = x["NAa"] * (x["AP"] * x["ra"] * sum(x["pva"]) + x["pva"][-1])
        vb = x["NAb"] * (x["AP"] * x["rb"] * sum(x["pvb"]) + x["pvb"][-1])
        return va / vb
    if formula == "equity_receive_pay_fixed":
        return x["NA"] * (x["equity_return"] - x["AP"] * x["rfix"])
    if formula == "equity_for_equity":
        return x["NA"] * (x["return_a"] - x["return_b"])
    if formula == "equity_receive_pay_floating":
        return x["NA"] * (x["equity_return"] - x["AP"] * x["rfloat"])
    if formula == "equity_total_return_pay_fixed":
        equity_return = (x["St"] - x["Sprev"] + x["dividend"]) / x["Sprev"]
        return x["NA"] * (equity_return - x["AP"] * x["rfix"])
    if formula == "equity_swap_value":
        return x["VFIX"] - (x["St"] / x["Sprev"]) * x["NAE"] - x["pv_par_difference"]
    if formula == "equity_break_even_level":
        return x["Sprev"] * (x["VFIX"] - x["pv_par_difference"]) / x["NAE"]
    if formula == "equity_break_even_from_pv":
        vfix = x["NAE"] * x["rfix"] * x["AP"] * sum(x["pv"]) + x["par"] * x["pv"][-1]
        pv_difference = (x["par"] - x["NAE"]) * x["pv"][-1]
        return x["Sprev"] * (vfix - pv_difference) / x["NAE"]
    raise KeyError(f"unknown formula: {formula}")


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
    if module not in MODULES or difficulty not in DIFFICULTIES:
        raise ValueError(f"bad module or difficulty for {code}")
    computed = primary(formula, inputs)
    answer = half_up(computed, decimals)
    question = {
        "code": code,
        "module": module,
        "title": title,
        "difficulty": difficulty,
        "coverage_ids": [code],
        "source_ref": source_ref,
        "stem": stem,
        "exhibit": exhibit,
        "rounding": rounding,
        "answer": {"value": answer, "decimals": decimals, "unit": unit},
        "verification": {"computed": computed, "method": f"Primary Python calculation: {formula}"},
        "layout": layout,
        "audit": {"formula": formula, "inputs": inputs, "edge": edge},
    }
    if working_lines is not None:
        question["working_lines"] = working_lines
    questions_by_difficulty[difficulty].append(question)


# Easy: three questions per official submodule.
add("carry-expiration-payoff", MODULES[0], "Easy", "Carry - Long forward expiration payoff", "LM1 printed p. 9, PDF p. 15", "A long forward covers 80 units of an asset. Its delivery price is 242.00 per unit, and the spot price at expiration is 250.00. Calculate the total expiration value of the long position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "forward_expiry_long_total", {"ST": 250.0, "F0": 242.0, "units": 80}, edge=True)
add("carry-futures-intraday", MODULES[0], "Easy", "Carry - Intraday futures value", "LM1 printed pp. 9-10, PDF pp. 15-16", "A trader is long two futures contracts. Each contract has a multiplier of 50. The previous settlement price was 1,868.40, and the current futures price before today's settlement is 1,875.60. Calculate the position's accumulated intraday value.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "futures_intraday_total", {"contracts": 2, "multiplier": 50, "current": 1875.6, "previous": 1868.4}, edge=True)
add("carry-annual-price", MODULES[0], "Easy", "Carry - Forward price without cash flows", "LM1 printed pp. 10-13, PDF pp. 16-19", "An asset with no cash flows has a spot price of 125.00. The six-month risk-free rate is 4.00% quoted with annual compounding. Calculate the no-arbitrage six-month forward price.", "Round to 2 decimal places.", 2, "currency units", "annual_forward", {"S": 125.0, "r": 0.04, "T": 0.5})

add("equity-index-price", MODULES[1], "Easy", "Equity - Index futures price", "LM1 printed pp. 21-22, PDF pp. 27-28", "An equity index is at 4,200. The continuously compounded financing rate is 2.80%, the continuously compounded dividend yield is 3.60%, and the futures contract expires in three months. Calculate the no-arbitrage futures price.", "Round to 2 decimal places.", 2, "index points", "continuous_forward", {"S": 4200.0, "r": 0.028, "cc": 0.0, "cb": 0.036, "T": 0.25})
add("equity-discrete-dividend", MODULES[1], "Easy", "Equity - Single-stock forward with dividend", "LM1 printed pp. 22-23, PDF pp. 28-29", "A stock trades at 84.00 and will pay a 1.80 dividend on the same day a three-month forward expires. The annual risk-free rate is 4.00% with annual compounding. Calculate the no-arbitrage forward price.", "Round to 2 decimal places.", 2, "currency units", "discrete_dividend_forward", {"S": 84.0, "r": 0.04, "T": 0.25, "dividends": [[1.8, 0.25]]}, edge=True)
add("equity-futures-reset", MODULES[1], "Easy", "Equity - Value after futures settlement", "LM1 printed pp. 23-24, PDF pp. 29-30", "An equity futures position has just been marked to market and its gain has been credited to the margin account. Calculate the contract's value immediately after that daily settlement.", "Round to 2 decimal places.", 2, "currency units", "zero", {}, edge=True)

add("fra-deposit-interest", MODULES[2], "Easy", "Interest rate - MRR deposit interest", "LM1 printed pp. 24-25, PDF pp. 30-31", "A 120-day market-reference-rate deposit has a notional amount of 8,000,000 and an annual add-on rate of 3.60% using ACT/360. Calculate the interest paid at maturity.", "Round to the nearest currency unit.", 0, "currency units", "deposit_interest", {"NA": 8000000.0, "L": 0.036, "days": 120})
add("fra-underlying-period", MODULES[2], "Easy", "Interest rate - FRA underlying period", "LM1 printed pp. 25-26, PDF pp. 31-32", "A 2 by 8 FRA expires two months after initiation. Using the module's 30-days-per-month convention, calculate the number of days in the underlying market-reference-rate period.", "Round to the nearest day.", 0, "days", "fra_underlying_days", {"start_month": 2, "end_month": 8}, edge=True)
add("fra-rate-count", MODULES[2], "Easy", "Interest rate - Number of FRA rates", "LM1 printed pp. 29-30, PDF pp. 35-36", "Spot market-reference rates are available for five distinct maturities. If one FRA rate can be formed from every ordered maturity pair in which the first maturity is shorter than the second, calculate the number of distinct FRA rates available.", "Round to the nearest whole rate.", 0, "rates", "fra_count", {"spot_maturities": 5})

add("bond-accrued-interest", MODULES[3], "Easy", "Fixed income - Accrued interest", "LM1 printed p. 33, PDF p. 39", "A bond has par value 1,000, a 6.00% annual coupon paid semiannually, and a 180-day coupon period. Seventy-five days have elapsed since the last coupon. Calculate accrued interest.", "Round to 2 decimal places.", 2, "currency units", "accrued_interest", {"NAD": 75, "NTD": 180, "annual_coupon_amount": 60.0, "payments_per_year": 2})
add("bond-dirty-price", MODULES[3], "Easy", "Fixed income - Full bond price", "LM1 printed pp. 33-35, PDF pp. 39-41", "A bond's quoted clean price is 102.40 per 100 of par and accrued interest is 0.85 per 100 of par. Calculate the full, or dirty, spot price.", "Round to 2 decimal places.", 2, "per 100 par", "dirty_price", {"clean": 102.4, "AI": 0.85})
add("bond-adjusted-futures", MODULES[3], "Easy", "Fixed income - Conversion-factor adjusted price", "LM1 printed pp. 33-35, PDF pp. 39-41", "A bond futures contract is quoted at 128.50 and the deliverable bond's conversion factor is 0.8200. Calculate the conversion-factor adjusted futures price.", "Round to 3 decimal places.", 3, "per 100 par", "adjusted_futures_price", {"Q": 128.5, "CF": 0.82})

add("irs-net-payment", MODULES[4], "Easy", "Interest swap - Receive-fixed net payment", "LM1 printed pp. 42-43, PDF pp. 48-49", "A receive-fixed, pay-floating interest rate swap has notional amount 50,000,000, a 90/360 accrual period, a fixed annual rate of 3.20%, and a floating annual rate of 3.60%. Calculate the net cash flow to the receive-fixed party. Use a negative sign for an outflow.", "Round to the nearest currency unit.", 0, "currency units", "swap_net_receive_fixed", {"NA": 50000000.0, "AP": 0.25, "rfix": 0.032, "rfloat": 0.036})
add("irs-pv-factor", MODULES[4], "Easy", "Interest swap - Present value factor", "LM1 printed pp. 44-45, PDF pp. 50-51", "The 270-day spot rate is 2.70% on a simple annual basis using 30/360. Calculate the present value factor for one currency unit paid in 270 days.", "Round to 6 decimal places.", 6, "", "simple_pv_factor", {"spot": 0.027, "time": 0.75})
add("irs-synthetic-floating", MODULES[4], "Easy", "Interest swap - Synthetic floating-rate liability", "LM1 printed pp. 41-42, PDF pp. 47-48", "A company has 40,000,000 of fixed-rate debt and enters a receive-fixed, pay-floating swap whose fixed receipt exactly offsets the bond coupon. The floating rate for the next half-year is 4.60%. Calculate the company's net half-year cash flow after combining the debt and swap. Use a negative sign for an outflow.", "Round to the nearest currency unit.", 0, "currency units", "synthetic_floating_cashflow", {"NA": 40000000.0, "AP": 0.5, "rfloat": 0.046}, edge=True)

add("currency-notional", MODULES[5], "Easy", "Currency swap - Matched notional amount", "LM1 printed pp. 49-51, PDF pp. 55-57", "A fixed-for-fixed currency swap exchanges 150,000,000 units of currency A. The spot rate is 1.25 units of currency A per unit of currency B. Calculate the matched notional amount in currency B.", "Round to the nearest currency unit.", 0, "currency units", "currency_notional", {"NAa": 150000000.0, "S": 1.25})
add("currency-initial-value", MODULES[5], "Easy", "Currency swap - Initial value from bond notionals", "LM1 printed pp. 49-50, PDF pp. 55-56", "At initiation, the currency-A bond value is 80,000,000 and the currency-B bond value is 64,000,000. The spot rate is 1.25 units of currency A per unit of currency B. Calculate the value of a receive-A, pay-B currency swap in currency A.", "Round to the nearest currency unit.", 0, "currency units", "currency_swap_value_from_bonds", {"Va": 80000000.0, "Vb": 64000000.0, "S": 1.25})
add("currency-final-payment", MODULES[5], "Easy", "Currency swap - Final leg payment", "LM1 printed pp. 48-50, PDF pp. 54-56", "A fixed-for-fixed currency swap has a currency-B notional amount of 50,000,000, quarterly payments, and a 2.00% annual fixed rate on the B leg. Principal is exchanged at maturity. Calculate the final B-currency payment, including the last coupon and principal.", "Round to the nearest currency unit.", 0, "currency units", "currency_final_leg_payment", {"NAb": 50000000.0, "AP": 0.25, "rfix": 0.02}, edge=True)

add("equity-swap-positive", MODULES[6], "Easy", "Equity swap - Positive equity return", "LM1 printed pp. 56-58, PDF pp. 62-64", "A receive-equity, pay-fixed swap has notional amount 5,000,000 and quarterly settlement. The equity return for the quarter is 3.00%, and the annual fixed rate is 1.60%. Calculate the net cash flow to the receive-equity party.", "Round to the nearest currency unit. Use a negative sign for an outflow.", 0, "currency units", "equity_receive_pay_fixed", {"NA": 5000000.0, "equity_return": 0.03, "AP": 0.25, "rfix": 0.016})
add("equity-swap-negative", MODULES[6], "Easy", "Equity swap - Negative equity return", "LM1 printed pp. 57-58, PDF pp. 63-64", "A receive-equity, pay-fixed swap has notional amount 7,000,000 and semiannual settlement. The equity return for the half-year is -4.50%, and the annual fixed rate is 2.00%. Calculate the net cash flow to the receive-equity party.", "Round to the nearest currency unit. Use a negative sign for an outflow.", 0, "currency units", "equity_receive_pay_fixed", {"NA": 7000000.0, "equity_return": -0.045, "AP": 0.5, "rfix": 0.02}, edge=True)
add("equity-for-equity", MODULES[6], "Easy", "Equity swap - Equity-for-equity cash flow", "LM1 printed pp. 56-57, PDF pp. 62-63", "An equity-for-equity swap has notional amount 10,000,000. Over the settlement period, equity A returns 2.30% and equity B returns -1.20%. Calculate the net cash flow to the party receiving equity A and paying equity B.", "Round to the nearest currency unit. Use a negative sign for an outflow.", 0, "currency units", "equity_for_equity", {"NA": 10000000.0, "return_a": 0.023, "return_b": -0.012})

# CFA-style exam level: five questions per submodule.
add("carry-continuous-price", MODULES[0], "CFA-style exam level", "Carry - Continuous-compounding forward price", "LM1 printed pp. 11-13, PDF pp. 17-19", "An asset with no cash flows has a spot price of 900.00. The continuously compounded risk-free rate is 3.20%, and a forward expires in nine months. Calculate the no-arbitrage forward price.", "Round to 2 decimal places.", 2, "currency units", "continuous_forward", {"S": 900.0, "r": 0.032, "T": 0.75})
add("carry-overpriced-profit", MODULES[0], "CFA-style exam level", "Carry - Overpriced forward arbitrage profit", "LM1 printed pp. 13-15, PDF pp. 19-21", "An asset with no cash flows trades at 205.00. The one-year risk-free rate is 4.00% with annual compounding. A one-year forward is quoted at 216.00. An arbitrageur carries 25 units and sells the forward. Calculate the total risk-free profit at expiration.", "Round to 2 decimal places.", 2, "currency units", "carry_profit_total", {"market": 216.0, "S": 205.0, "r": 0.04, "T": 1.0, "units": 25})
add("carry-underpriced-profit", MODULES[0], "CFA-style exam level", "Carry - Reverse-carry arbitrage profit", "LM1 printed pp. 14-15, PDF pp. 20-21", "An asset with no cash flows trades at 150.00. The six-month risk-free rate is 3.00% with annual compounding. A six-month forward is quoted at 149.00. An arbitrageur reverse-carries 40 units and buys the forward. Calculate the total risk-free profit at expiration.", "Round to 2 decimal places.", 2, "currency units", "reverse_carry_profit_total", {"market": 149.0, "S": 150.0, "r": 0.03, "T": 0.5, "units": 40})
add("carry-interim-value", MODULES[0], "CFA-style exam level", "Carry - Interim long-forward value", "LM1 printed pp. 16-18, PDF pp. 22-24", "A long forward was entered at a delivery price of 330.00. The current forward price for the same expiration is 338.00. There are 0.40 years remaining, the annual risk-free rate is 4.50%, and the contract covers 100 units. Calculate the current value of the long position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "forward_value_difference_total", {"Ft": 338.0, "F0": 330.0, "r": 0.045, "remaining": 0.4, "units": 100})
add("carry-cost-benefit-price", MODULES[0], "CFA-style exam level", "Carry - Price with costs and benefits", "LM1 printed pp. 18-20, PDF pp. 24-26", "A productive asset has a spot price of 800.00. Over the six-month forward horizon, the present value of carry costs is 6.00 and the present value of carry benefits is 18.00. The annual risk-free rate is 5.00% with annual compounding. Calculate the no-arbitrage forward price.", "Round to 2 decimal places.", 2, "currency units", "forward_with_pv_carry", {"S": 800.0, "CC0": 6.0, "CB0": 18.0, "r": 0.05, "T": 0.5})

add("equity-forward-current-value", MODULES[1], "CFA-style exam level", "Equity - Existing forward value", "LM1 printed pp. 22-23, PDF pp. 28-29", "A long equity forward has a delivery price of 510.00 and six months remaining. The stock now trades at 525.00, there are no dividends before expiration, and the annual risk-free rate is 3.50%. The contract covers 40 shares. Calculate the current value of the long position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "equity_forward_spot_value_total", {"F0": 510.0, "St": 525.0, "r": 0.035, "remaining": 0.5, "units": 40})
add("equity-short-dividend-value", MODULES[1], "CFA-style exam level", "Equity - Short forward after dividend announcement", "LM1 printed pp. 23-24, PDF pp. 29-30", "A short equity forward covers 100 shares, has a delivery price of 300.00, and has six months remaining. The stock trades at 292.00. A 2.40 dividend will be paid three months from now, and the annual risk-free rate is 2.50%. Calculate the current value of the short position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "short_forward_dividend_total", {"F0": 300.0, "St": 292.0, "r": 0.025, "remaining": 0.5, "dividends": [[2.4, 0.25]], "units": 100}, edge=True)
add("equity-multiple-dividends", MODULES[1], "CFA-style exam level", "Equity - Forward with two dividends", "LM1 printed pp. 18-23, PDF pp. 24-29", "A stock trades at 150.00. A nine-month forward is being priced. Dividends of 1.20 and 1.30 will be paid in three and six months, respectively. The annual risk-free rate is 3.00% with annual compounding. Calculate the no-arbitrage forward price.", "Round to 2 decimal places.", 2, "currency units", "discrete_dividend_forward", {"S": 150.0, "r": 0.03, "T": 0.75, "dividends": [[1.2, 0.25], [1.3, 0.5]]})
add("equity-futures-position", MODULES[1], "CFA-style exam level", "Equity - Intraday futures position", "LM1 printed pp. 9-10 and 23-24, PDF pp. 15-16 and 29-30", "A trader is long six equity-index futures contracts with a multiplier of 25 per index point. The prior settlement price was 5,004.20 and the current futures price before settlement is 5,020.80. Calculate the accumulated value of the position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "futures_intraday_total", {"contracts": 6, "multiplier": 25, "current": 5020.8, "previous": 5004.2})
add("equity-implied-spot", MODULES[1], "CFA-style exam level", "Equity - Spot index implied by futures", "LM1 printed pp. 21-22, PDF pp. 27-28", "A four-tenths-year equity-index futures contract is priced at 3,980. The continuously compounded financing rate is 2.60% and the continuously compounded dividend yield is 1.80%. Calculate the spot index level implied by no-arbitrage pricing.", "Round to 2 decimal places.", 2, "index points", "spot_from_continuous_forward", {"F": 3980.0, "r": 0.026, "q": 0.018, "T": 0.4})

add("fra-fixed-rate", MODULES[2], "CFA-style exam level", "Interest rate - Price a 3 by 9 FRA", "LM1 printed pp. 28-30, PDF pp. 34-36", "The 90-day market-reference rate is 2.20% and the 270-day rate is 2.80%, both quoted on an annual add-on basis using 30/360. Calculate the no-arbitrage fixed rate on a 3 by 9 FRA.", "Report as an annualized percentage, rounded to 3 decimal places.", 3, "%", "fra_rate_pct", {"Lh": 0.022, "LT": 0.028, "h": 0.25, "T": 0.75, "m": 0.5})
add("fra-long-settlement", MODULES[2], "CFA-style exam level", "Interest rate - Long FRA advanced settlement", "LM1 printed pp. 26-28, PDF pp. 32-34", "At expiration of a receive-floating FRA, the notional amount is 15,000,000, the observed 90-day market-reference rate is 3.40%, the fixed FRA rate is 2.90%, and the discount rate is 3.20%. The contract is advanced set and advanced settled using 90/360. Calculate the settlement amount to the long party.", "Round to the nearest currency unit. Use a negative sign for a payment.", 0, "currency units", "fra_long_settlement", {"NA": 15000000.0, "Lm": 0.034, "FRA0": 0.029, "m": 0.25, "D": 0.032}, edge=True)
add("fra-short-settlement", MODULES[2], "CFA-style exam level", "Interest rate - Short FRA advanced settlement", "LM1 printed pp. 26-28, PDF pp. 32-34", "At expiration of a receive-fixed FRA, the notional amount is 12,000,000, the observed 180-day market-reference rate is 4.40%, the fixed FRA rate is 4.10%, and the discount rate is 4.30%. The contract is advanced set and advanced settled using 180/360. Calculate the settlement amount to the short party.", "Round to the nearest currency unit. Use a negative sign for a payment.", 0, "currency units", "fra_short_settlement", {"NA": 12000000.0, "Lm": 0.044, "FRA0": 0.041, "m": 0.5, "D": 0.043}, edge=True)
add("fra-interim-value", MODULES[2], "CFA-style exam level", "Interest rate - Existing long FRA value", "LM1 printed pp. 31-32, PDF pp. 37-38", "A receive-floating FRA has notional amount 25,000,000 and an original fixed rate of 2.50%. A new offsetting FRA for the same 90-day underlying period is quoted at 3.10%. The appropriate discount rate is 2.80%, and the certain offsetting cash flow is 0.50 years from the valuation date. Calculate the current value of the original long FRA.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "fra_long_value", {"NA": 25000000.0, "FRAg": 0.031, "FRA0": 0.025, "m": 0.25, "D": 0.028, "discount_time": 0.5})
add("fra-value-from-spots", MODULES[2], "CFA-style exam level", "Interest rate - Reprice then value an FRA", "LM1 printed pp. 29-32, PDF pp. 35-38", "A receive-floating FRA has notional amount 20,000,000, an original fixed rate of 1.50%, and a 90-day underlying period. At valuation, the 90-day spot rate is 1.80% and the 180-day spot rate is 2.10%, on 30/360. Use the 180-day rate to discount over 180 days. First calculate the new FRA rate, then calculate the value of the original FRA.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "fra_long_value_from_spots", {"NA": 20000000.0, "FRA0": 0.015, "Lh": 0.018, "LT": 0.021, "h": 0.25, "T": 0.5, "m": 0.25, "D": 0.021, "discount_time": 0.5}, layout="full")

add("bond-equilibrium-quote", MODULES[3], "CFA-style exam level", "Fixed income - Equilibrium quoted futures price", "LM1 printed pp. 34-37, PDF pp. 40-43", "A deliverable bond has a clean price of 111.20 and accrued interest of 0.15 per 100 par. A three-month futures contract has a conversion factor of 0.7600. At futures expiration, accrued interest will be 0.45. No coupon is paid before expiration, and the annual risk-free rate is 1.20%. Calculate the no-arbitrage quoted futures price.", "Round to 3 decimal places.", 3, "per 100 par", "equilibrium_quoted_bond_futures", {"B0": 111.2, "AI0": 0.15, "AIT": 0.45, "FVCI": 0.0, "r": 0.012, "T": 0.25, "CF": 0.76})
add("bond-coupon-carry", MODULES[3], "CFA-style exam level", "Fixed income - Futures price with coupon carry", "LM1 printed pp. 34-37, PDF pp. 40-43", "A bond has a clean price of 98.70 and accrued interest of 0.40 per 100 par. A six-month futures contract has a conversion factor of 0.9100. Accrued interest at expiration will be 0.90. A coupon of 2.50 per 100 par will be paid three months from now. The annual risk-free rate is 2.00%. Calculate the no-arbitrage quoted futures price.", "Round to 3 decimal places.", 3, "per 100 par", "equilibrium_quoted_bond_futures_coupon", {"B0": 98.7, "AI0": 0.4, "AIT": 0.9, "coupon": 2.5, "coupon_time": 0.25, "r": 0.02, "T": 0.5, "CF": 0.91}, edge=True)
add("bond-forward-value", MODULES[3], "CFA-style exam level", "Fixed income - Bond forward position value", "LM1 printed pp. 37-38, PDF pp. 43-44", "A trader is long four bond forward contracts, each with notional amount 200,000. The delivery price was 142.00 per 100 par. The current forward price is 144.50, one quarter-year remains, and the annual discount rate is 1.00%. Calculate the current value of the position.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "bond_forward_position_value", {"F0": 142.0, "Ft": 144.5, "remaining": 0.25, "r": 0.01, "notional_per_contract": 200000.0, "contracts": 4})
add("bond-arbitrage-expiry", MODULES[3], "CFA-style exam level", "Fixed income - Overpriced futures arbitrage profit", "LM1 printed pp. 35-37, PDF pp. 41-43", "A bond has a clean price of 109.00 and accrued interest of 0.20 per 100 par. The present value of coupons paid during the six-month futures horizon is 1.50. The annual financing rate is 1.50%. The quoted futures price is 126.00, the conversion factor is 0.8800, and accrued interest at delivery is 0.30. Calculate the carry-arbitrage profit at futures expiration per 100 par.", "Round to 4 decimal places.", 4, "per 100 par", "bond_arbitrage_profit_at_expiry", {"B0": 109.0, "AI0": 0.2, "PVCI": 1.5, "r": 0.015, "T": 0.5, "Q": 126.0, "CF": 0.88, "AIT": 0.3})
add("bond-arbitrage-pv", MODULES[3], "CFA-style exam level", "Fixed income - Present value of arbitrage profit", "LM1 printed pp. 35-37, PDF pp. 41-43", "Use the following bond-futures data per 100 par: clean bond price 109.00, current accrued interest 0.20, present value of coupons during the six-month horizon 1.50, annual financing rate 1.50%, quoted futures price 126.00, conversion factor 0.8800, and delivery-date accrued interest 0.30. Calculate the time-zero present value of the arbitrage profit.", "Round to 4 decimal places.", 4, "per 100 par", "bond_arbitrage_profit_pv", {"B0": 109.0, "AI0": 0.2, "PVCI": 1.5, "r": 0.015, "T": 0.5, "Q": 126.0, "CF": 0.88, "AIT": 0.3})

add("irs-annual-swap-rate", MODULES[4], "CFA-style exam level", "Interest swap - Annual fixed swap rate", "LM1 printed pp. 44-46, PDF pp. 50-52", "A four-year interest rate swap settles annually. The present value factors for Years 1 through 4 are 0.9700, 0.9400, 0.9100, and 0.8800. Calculate the equilibrium annual fixed swap rate.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "swap_rate_pct", {"pv": [0.97, 0.94, 0.91, 0.88], "AP": 1.0})
add("irs-quarterly-swap-rate", MODULES[4], "CFA-style exam level", "Interest swap - Quarterly fixed swap rate", "LM1 printed pp. 44-46, PDF pp. 50-52", "A one-year interest rate swap settles quarterly using 90/360. The present value factors for the four settlement dates are 0.9950, 0.9880, 0.9800, and 0.9710. Calculate the annualized equilibrium fixed swap rate.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "swap_rate_pct", {"pv": [0.995, 0.988, 0.98, 0.971], "AP": 0.25}, edge=True)
add("irs-fixed-bond-value", MODULES[4], "CFA-style exam level", "Interest swap - Fixed-bond replication value", "LM1 printed pp. 43-45, PDF pp. 49-51", "A fixed-rate bond used to replicate a swap has par value 1, a quarterly coupon of 0.0100, and present value factors 0.9950, 0.9880, 0.9800, and 0.9710. Calculate the bond's value per unit of par.", "Round to 6 decimal places.", 6, "per 1 par", "fixed_bond_value_per_par", {"coupon": 0.01, "pv": [0.995, 0.988, 0.98, 0.971]})
add("irs-receive-fixed-value", MODULES[4], "CFA-style exam level", "Interest swap - Receive-fixed swap value", "LM1 printed pp. 45-48, PDF pp. 51-54", "A receive-fixed swap has notional amount 100,000,000, semiannual settlement, an original fixed rate of 3.00%, and a current offsetting fixed rate of 2.40%. The sum of present value factors for the remaining payments is 5.60. Calculate the current value to the receive-fixed party.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "receive_fixed_swap_value", {"NA": 100000000.0, "AP": 0.5, "r0": 0.03, "rt": 0.024, "pv": [5.6]})
add("irs-pay-fixed-value", MODULES[4], "CFA-style exam level", "Interest swap - Pay-fixed swap value", "LM1 printed pp. 45-48, PDF pp. 51-54", "A pay-fixed swap has notional amount 60,000,000, quarterly settlement, an original fixed rate of 1.70%, and a current offsetting fixed rate of 2.20%. The sum of present value factors for the remaining payments is 7.40. Calculate the current value to the pay-fixed party.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "pay_fixed_swap_value", {"NA": 60000000.0, "AP": 0.25, "r0": 0.017, "rt": 0.022, "pv": [7.4]})

add("currency-rate-a", MODULES[5], "CFA-style exam level", "Currency swap - Fixed rate in currency A", "LM1 printed pp. 50-52, PDF pp. 56-58", "A one-year fixed-for-fixed currency swap settles quarterly. Currency A present value factors are 0.9900, 0.9780, 0.9650, and 0.9500. Calculate the annualized equilibrium fixed rate on the currency-A leg.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "swap_rate_pct", {"pv": [0.99, 0.978, 0.965, 0.95], "AP": 0.25})
add("currency-rate-b", MODULES[5], "CFA-style exam level", "Currency swap - Fixed rate in currency B", "LM1 printed pp. 50-52, PDF pp. 56-58", "A one-year fixed-for-fixed currency swap settles quarterly. Currency B present value factors are 0.9970, 0.9930, 0.9880, and 0.9820. Calculate the annualized equilibrium fixed rate on the currency-B leg.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "swap_rate_pct", {"pv": [0.997, 0.993, 0.988, 0.982], "AP": 0.25})
add("currency-value-a", MODULES[5], "CFA-style exam level", "Currency swap - Value in currency A", "LM1 printed pp. 53-56, PDF pp. 59-62", "At the valuation date, the fixed bond representing received currency-A cash flows is worth 105,000,000 units of A. The fixed bond representing paid currency-B cash flows is worth 82,000,000 units of B. The spot rate is 1.24 units of A per unit of B. Calculate the receive-A, pay-B swap value in currency A.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "currency_swap_value_from_bonds", {"Va": 105000000.0, "Vb": 82000000.0, "S": 1.24})
add("currency-opposite-value", MODULES[5], "CFA-style exam level", "Currency swap - Opposite-party value in currency B", "LM1 printed pp. 53-56, PDF pp. 59-62", "A receive-A, pay-B currency swap has a currency-A bond value of 72,000,000, a currency-B bond value of 60,000,000, and a spot rate of 1.18 units of A per unit of B. Calculate the swap value to the opposite party, expressed in currency B.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "currency_swap_opposite_value_b", {"Va": 72000000.0, "Vb": 60000000.0, "S": 1.18}, edge=True)
add("currency-periodic-payment", MODULES[5], "CFA-style exam level", "Currency swap - Periodic fixed-leg payment", "LM1 printed pp. 51-53, PDF pp. 57-59", "A quarterly fixed-for-fixed currency swap has a currency-A notional amount of 100,000,000 and an annual fixed rate of 2.70% on that leg. Calculate each quarterly payment in currency A. The two currency legs are paid separately and are not netted.", "Round to the nearest currency unit.", 0, "currency units", "currency_periodic_payment", {"NA": 100000000.0, "AP": 0.25, "rfix": 0.027}, edge=True)

add("equity-pay-floating", MODULES[6], "CFA-style exam level", "Equity swap - Pay-floating cash flow", "LM1 printed pp. 56-57, PDF pp. 62-63", "A receive-equity, pay-floating swap has notional amount 12,000,000 and quarterly settlement. The equity return for the quarter is 1.80%, and the annual floating rate set at the start of the quarter is 3.20%. Calculate the net cash flow to the receive-equity party.", "Round to the nearest currency unit. Use a negative sign for an outflow.", 0, "currency units", "equity_receive_pay_floating", {"NA": 12000000.0, "equity_return": 0.018, "AP": 0.25, "rfloat": 0.032})
add("equity-fixed-rate", MODULES[6], "CFA-style exam level", "Equity swap - Comparable fixed rate", "LM1 printed pp. 58-60, PDF pp. 64-66", "A four-year receive-equity, pay-fixed swap settles annually. Present value factors for the settlement dates are 0.9800, 0.9500, 0.9200, and 0.8850. Calculate the equilibrium annual fixed rate for the equity swap.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "swap_rate_pct", {"pv": [0.98, 0.95, 0.92, 0.885], "AP": 1.0})
add("equity-total-return", MODULES[6], "CFA-style exam level", "Equity swap - Total-return leg with dividend", "LM1 printed pp. 56-58, PDF pp. 62-64", "A receive-total-equity-return, pay-fixed swap has notional amount 8,000,000 and annual settlement. The reference equity began the period at 100, ended at 104, and paid a dividend of 2 during the period. The annual fixed rate is 1.00%. Calculate the net cash flow to the receive-equity party.", "Round to the nearest currency unit. Use a negative sign for an outflow.", 0, "currency units", "equity_total_return_pay_fixed", {"NA": 8000000.0, "Sprev": 100.0, "St": 104.0, "dividend": 2.0, "AP": 1.0, "rfix": 0.01}, edge=True)
add("equity-swap-current-value", MODULES[6], "CFA-style exam level", "Equity swap - Current receive-fixed value", "LM1 printed pp. 59-61, PDF pp. 65-67", "A receive-fixed, pay-equity swap has an implied fixed-bond value of 10,180,000. The equity notional is 10,000,000, the equity level at the last reset was 100, and the current level is 103. The implied bond par equals the equity notional. Calculate the swap's current value to the receive-fixed party.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "equity_swap_value", {"VFIX": 10180000.0, "St": 103.0, "Sprev": 100.0, "NAE": 10000000.0, "pv_par_difference": 0.0})
add("equity-break-even-level", MODULES[6], "CFA-style exam level", "Equity swap - Break-even equity level", "LM1 printed pp. 59-61, PDF pp. 65-67", "A receive-fixed, pay-equity swap has an implied fixed-bond value of 15,360,000. The equity notional and bond par are both 15,000,000, and the equity level at the last reset was 120. Calculate the current equity level that would make the swap value zero.", "Round to 3 decimal places.", 3, "index points", "equity_break_even_level", {"VFIX": 15360000.0, "Sprev": 120.0, "NAE": 15000000.0, "pv_par_difference": 0.0})

# Very difficult: two closed-form, calculator-solvable questions per submodule.
add("carry-interim-cost-benefit", MODULES[0], "Very difficult", "Carry - Interim value with costs and benefits", "LM1 printed pp. 16-20, PDF pp. 22-26", "A long forward was initiated at 1,035.00 per unit. Five months remain. The underlying now trades at 1,060.00; the present values at the valuation date of remaining carry costs and benefits are 4.50 and 22.00, respectively. The annual risk-free rate is 3.00%, and the contract covers 20 units. Calculate the current value of the long position.", "Round to 2 decimal places. Use a negative sign for a loss.", 2, "currency units", "interim_carry_value_total", {"F0": 1035.0, "St": 1060.0, "CCt": 4.5, "CBt": 22.0, "r": 0.03, "remaining": 5 / 12, "units": 20}, layout="full", working_lines=24)
add("carry-implied-benefit-yield", MODULES[0], "Very difficult", "Carry - Implied continuous carry benefit", "LM1 printed pp. 20-21, PDF pp. 26-27", "An asset has a spot price of 1,000 and a nine-month forward price of 975. The continuously compounded financing rate is 2.50%, and continuous carry costs are 0.60%. Using the continuous carry model, calculate the continuously compounded carry-benefit yield implied by the forward price.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "solve_carry_benefit_yield_pct", {"F": 975.0, "S": 1000.0, "r": 0.025, "cc": 0.006, "T": 0.75}, layout="full", working_lines=24)

add("equity-implied-dividend-yield", MODULES[1], "Very difficult", "Equity - Implied continuous dividend yield", "LM1 printed pp. 21-22, PDF pp. 27-28", "An equity index is at 6,200 and its six-month futures price is 6,100. The continuously compounded financing rate is 3.00%. Calculate the continuously compounded dividend yield implied by no-arbitrage pricing.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "yield_from_continuous_forward_pct", {"F": 6100.0, "S": 6200.0, "r": 0.03, "T": 0.5}, layout="full", working_lines=24)
add("equity-target-short-value", MODULES[1], "Very difficult", "Equity - Spot level for a target short value", "LM1 printed pp. 18-24, PDF pp. 24-30", "A short equity forward covers 100 shares, has a delivery price of 250.00, and has six months remaining. A 3.00 dividend will be paid in three months, and the annual risk-free rate is 4.00%. Calculate the current stock price at which the short position would have a positive value of exactly 1,200.00.", "Round to 2 decimal places.", 2, "currency units", "spot_for_target_short_value", {"F0": 250.0, "r": 0.04, "remaining": 0.5, "dividends": [[3.0, 0.25]], "target": 1200.0, "units": 100}, layout="full", working_lines=24)

add("fra-implied-long-spot", MODULES[2], "Very difficult", "Interest rate - Recover the longer spot rate", "LM1 printed pp. 28-30, PDF pp. 34-36", "A 3 by 9 FRA has a no-arbitrage fixed rate of 3.40%. The 90-day market-reference spot rate is 2.20%. Rates use 30/360 and the add-on convention. Calculate the 270-day spot rate implied by these data.", "Report as an annualized percentage, rounded to 3 decimal places.", 3, "%", "long_spot_from_fra_pct", {"Lh": 0.022, "FRA": 0.034, "h": 0.25, "m": 0.5, "T": 0.75}, layout="full", working_lines=24)
add("fra-target-notional", MODULES[2], "Very difficult", "Interest rate - Notional for a target settlement", "LM1 printed pp. 26-28, PDF pp. 32-34", "At expiration, a receive-floating 180-day FRA observes a market-reference rate of 5.20%. The fixed FRA rate is 4.70%, and the discount rate is 5.00%. The contract is advanced set and advanced settled using 180/360. Calculate the notional amount that produces a settlement receipt of exactly 50,000.", "Round to the nearest currency unit.", 0, "currency units", "fra_notional_for_target", {"target": 50000.0, "Lm": 0.052, "FRA0": 0.047, "m": 0.5, "D": 0.05}, layout="full", working_lines=24)

add("bond-cheapest-deliverable", MODULES[3], "Very difficult", "Fixed income - Cheapest-to-deliver net cost", "LM1 printed pp. 33-34, PDF pp. 39-40", "A bond futures contract is quoted at 118.00. For this exercise, define each candidate's net delivery cost per 100 par as clean bond price minus quoted futures price times conversion factor. Candidate A has clean price 106.00 and conversion factor 0.9000; Candidate B has clean price 103.50 and conversion factor 0.8850; Candidate C has clean price 110.20 and conversion factor 0.9300. Calculate the lowest net delivery cost.", "Round to 3 decimal places. Use a negative sign when the invoice amount exceeds the clean price.", 3, "per 100 par", "ctd_net_delivery_cost", {"Q": 118.0, "candidates": [{"clean": 106.0, "CF": 0.9}, {"clean": 103.5, "CF": 0.885}, {"clean": 110.2, "CF": 0.93}]}, edge=True, exhibit={"headers": ["Candidate", "Clean price", "Conversion factor"], "rows": [["A", "106.00", "0.9000"], ["B", "103.50", "0.8850"], ["C", "110.20", "0.9300"]]}, layout="full", working_lines=18)
add("bond-implied-conversion-factor", MODULES[3], "Very difficult", "Fixed income - Implied equilibrium conversion factor", "LM1 printed pp. 34-37, PDF pp. 40-43", "A deliverable bond has clean price 104.80 and accrued interest 0.35 per 100 par. A nine-month futures contract is quoted at 121.40. Accrued interest at expiration will be 1.10, the future value at expiration of coupons paid during the contract is 2.20, and the annual financing rate is 2.40%. Calculate the conversion factor that would eliminate arbitrage.", "Round to 6 decimal places.", 6, "", "solve_conversion_factor", {"B0": 104.8, "AI0": 0.35, "AIT": 1.1, "FVCI": 2.2, "r": 0.024, "T": 0.75, "Q": 121.4}, layout="full", working_lines=24)

add("irs-implied-current-rate", MODULES[4], "Very difficult", "Interest swap - Rate implied by target value", "LM1 printed pp. 45-48, PDF pp. 51-54", "A receive-fixed swap has notional amount 100,000,000, semiannual settlement, and an original fixed rate of 4.00%. The sum of present value factors for remaining payments is 7.50. Calculate the current equilibrium fixed swap rate that would make the receive-fixed swap worth exactly 2,000,000.", "Report as a percentage, rounded to 3 decimal places.", 3, "%", "solve_current_swap_rate_pct", {"target": 2000000.0, "NA": 100000000.0, "AP": 0.5, "r0": 0.04, "pv": [7.5]}, layout="full", working_lines=24)
add("irs-bond-replication-value", MODULES[4], "Very difficult", "Interest swap - Full bond-replication value", "LM1 printed pp. 43-48, PDF pp. 49-54", "A receive-fixed, pay-floating swap is valued on a floating-rate reset date. The notional amount is 75,000,000. The fixed-leg coupon per unit notional is 0.0125, remaining present value factors are 0.9900, 0.9720, 0.9510, and 0.9250, and the floating-rate bond is worth par. Using the bond-replication approach, calculate the swap value to the receive-fixed party.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "swap_value_bond_replication", {"NA": 75000000.0, "coupon": 0.0125, "pv": [0.99, 0.972, 0.951, 0.925], "floating_bond_value": 1.0}, layout="full", working_lines=24)

add("currency-full-valuation", MODULES[5], "Very difficult", "Currency swap - Full two-bond valuation", "LM1 printed pp. 53-56, PDF pp. 59-62", "A receive-A, pay-B fixed-for-fixed currency swap has quarterly payments. The A notional is 100,000,000, fixed rate is 2.80%, and remaining A present value factors are 0.9950, 0.9860, and 0.9740. The B notional is 80,000,000, fixed rate is 1.60%, and remaining B present value factors are 0.9970, 0.9910, and 0.9830. The spot rate is 1.22 units of A per unit of B. Calculate the swap value in currency A.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "currency_swap_full_value", {"NAa": 100000000.0, "ra": 0.028, "pva": [0.995, 0.986, 0.974], "NAb": 80000000.0, "rb": 0.016, "pvb": [0.997, 0.991, 0.983], "AP": 0.25, "S": 1.22}, layout="full", working_lines=24)
add("currency-break-even-spot", MODULES[5], "Very difficult", "Currency swap - Break-even spot exchange rate", "LM1 printed pp. 53-56, PDF pp. 59-62", "A receive-A, pay-B fixed-for-fixed currency swap has semiannual payments. The A notional is 90,000,000, fixed rate is 3.00%, and remaining A present value factors are 0.9800 and 0.9500. The B notional is 70,000,000, fixed rate is 2.00%, and remaining B present value factors are 0.9900 and 0.9700. Calculate the spot exchange rate, in units of A per unit of B, that would make the swap value zero.", "Round to 6 decimal places.", 6, "", "currency_break_even_spot", {"NAa": 90000000.0, "ra": 0.03, "pva": [0.98, 0.95], "NAb": 70000000.0, "rb": 0.02, "pvb": [0.99, 0.97], "AP": 0.5}, layout="full", working_lines=24)

add("equity-par-difference", MODULES[6], "Very difficult", "Equity swap - Value when par differs from notional", "LM1 printed pp. 58-60, PDF pp. 64-66", "A receive-fixed, pay-equity swap has an implied fixed-bond value of 12,400,000. The equity notional is 12,000,000, the bond par is 13,000,000, and the maturity present value factor for the 1,000,000 par difference is 0.9400. The equity level moved from 100 at the last reset to 98. Calculate the current swap value to the receive-fixed party.", "Round to the nearest currency unit. Use a negative sign for a loss.", 0, "currency units", "equity_swap_value", {"VFIX": 12400000.0, "St": 98.0, "Sprev": 100.0, "NAE": 12000000.0, "pv_par_difference": 940000.0}, edge=True, layout="full", working_lines=24)
add("equity-break-even-from-pv", MODULES[6], "Very difficult", "Equity swap - Break-even level from cash-flow PVs", "LM1 printed pp. 58-61, PDF pp. 64-67", "A four-year receive-fixed, pay-equity swap settles annually. The equity notional and implied bond par are both 20,000,000, the fixed rate is 2.00%, and the equity level at the last reset was 125. Present value factors for the four remaining dates are 0.9900, 0.9700, 0.9500, and 0.9200. First value the implied fixed-rate bond, then calculate the current equity level that would make the swap value zero.", "Round to 3 decimal places.", 3, "index points", "equity_break_even_from_pv", {"NAE": 20000000.0, "par": 20000000.0, "rfix": 0.02, "AP": 1.0, "Sprev": 125.0, "pv": [0.99, 0.97, 0.95, 0.92]}, layout="full", working_lines=24)


def build_spec() -> dict[str, Any]:
    questions: list[dict[str, Any]] = []
    for difficulty in DIFFICULTIES:
        questions.extend(questions_by_difficulty[difficulty])
    for question_id, question in enumerate(questions, 1):
        question["id"] = question_id

    per_module = defaultdict(Counter)
    for question in questions:
        per_module[question["module"]][question["difficulty"]] += 1
    expected = Counter({"Easy": 3, "CFA-style exam level": 5, "Very difficult": 2})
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
        "title": "Derivatives LM1 - Numerical Workbook",
        "subtitle": "Original numerical practice | Pricing and Valuation of Forward Commitments",
        "disclaimer": "Not official CFA Institute material. Questions are original and numerically validated.",
        "source": {
            "file": SOURCE,
            "module": "Learning Module 1: Pricing and Valuation of Forward Commitments",
            "printed_pages": "3-80",
            "pdf_pages": "9-86",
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
