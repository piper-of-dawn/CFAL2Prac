# Pricing and Valuation of Forward Commitments — Source Audit

## Source boundary

- Authority: `PDF/CFAOfficial/CFA L2 B7 DERIVATIVES.pdf`
- Learning module: Learning Module 1, “Pricing and Valuation of Forward Commitments”
- Taught content and summary: printed pages 3–64, PDF pages 9–70
- Practice problems and solutions reviewed for boundary and convention checks: printed pages 65–80, PDF pages 71–86
- Extraction: page-aware `pdftotext -layout`; printed/PDF page pairs retained in every coverage row

No Schweser material, web source, adjacent learning module, or prior-knowledge-only rule was used. The source practice questions were reviewed but not copied or reproduced with changed numbers.

## Equal submodule allocation

The official LOS and section structure produce seven numerical submodules. Each receives exactly ten questions: three Easy, five CFA-style exam level, and two Very difficult. The full workbook therefore contains 70 questions with an exact 21/35/14 difficulty split.

| Submodule | Official scope and pages | Numerical coverage | Questions |
|---|---|---|---:|
| Carry Arbitrage and Generic Forwards | Introduction and Carry Arbitrage, printed pp. 3–21, PDF pp. 9–27 | Expiration payoff, convergence, intraday futures value and reset, annual and continuous pricing, carry/reverse-carry profit, interim valuation, costs, benefits, and implied net carry | 10 |
| Equity Forwards and Futures | Printed pp. 21–24, PDF pp. 27–30 | Continuous dividend yield, discrete dividends and timing, index and single-stock pricing, long/short valuation, futures marking to market, implied spot, and implied dividend yield | 10 |
| Interest Rate Forwards and Futures | Printed pp. 24–32, PDF pp. 30–38 | MRR add-on interest, FRA notation and periods, advanced settlement, long/short signs, FRA pricing from two spot rates, interim valuation, implied spot rate, and target notional | 10 |
| Fixed-Income Forwards and Futures | Printed pp. 33–39, PDF pp. 39–45 | Clean/dirty price, accrued interest, coupons as carry benefits, conversion factors, adjusted and quoted prices, delivery-date accrued interest, arbitrage profit, forward valuation, and cheapest-to-deliver comparison | 10 |
| Interest Rate Swaps | Printed pp. 39–48, PDF pp. 45–54 | Net fixed/floating payments, day-count accrual, discount factors, synthetic liability transformation, bond replication, fixed swap pricing, receive-fixed/pay-fixed valuation, and reverse rate solving | 10 |
| Currency Swaps | Printed pp. 48–56, PDF pp. 54–62 | Matched notionals, principal exchange, separately paid legs, two fixed rates, periodic payments, two-bond valuation, perspective/sign, currency conversion, full valuation, and break-even spot rate | 10 |
| Equity Swaps | Printed pp. 56–64, PDF pp. 62–70 | Equity-versus-fixed, equity-versus-floating, equity-versus-equity, positive and negative returns, dividends in total return, comparable fixed rate, bond/equity replication, par-notional difference, current value, and break-even equity level | 10 |

## Difficulty and solvability controls

- Easy: one or two direct sourced relations.
- CFA-style exam level: realistic data selection and two to four finite steps.
- Very difficult: reverse or multi-stage problems that remain closed form.
- Every requested output is one finite scalar with an explicit unit and rounding rule.
- No question requires learner-performed iteration, trial-and-guess, numerical optimization, simulation, calibration, or a custom solver.
- Standard powers, logarithms, present/future value operations, and finite arithmetic are available using paper and a CFA calculator.

## Numerical verification

The generator performs a primary full-precision calculation for every item. `verify_lm1_forward_commitments.py` independently recomputes all 70 answers using Decimal arithmetic and alternative algebra, verifies the stored rounding, rechecks the 10-question and 3/5/2 allocation inside every submodule, and applies inverse/reconstruction checks to reverse-solve questions.

The HTML renderer separately checks sequential IDs, scalar answers, answer-key parity, complete coverage mapping, exact global difficulty allocation, a matching specification hash, and the absence of remote dependencies.
