# Valuation of Contingent Claims — Source Audit

## Source boundary

- Authority: `PDF/CFAOfficial/CFA L2 B7 DERIVATIVES.pdf`
- Learning module: Learning Module 2, “Valuation of Contingent Claims”
- Taught content and summary: printed pages 81–144, PDF pages 87–150
- Practice problems and solutions reviewed only for boundary and convention checks: printed pages 145–155, PDF pages 151–161
- Extraction: page-aware `pdftotext -layout`; printed/PDF page pairs retained in every coverage row

No Schweser material, web source, adjacent module, or prior-knowledge-only rule supports a published question. The official examples and practice problems were reviewed but not copied or reproduced with substituted numbers.

## Equal submodule allocation

The 14 official LOS and 19 numbered sections were consolidated into ten coherent numerical submodules without dropping any LOS. Each submodule receives exactly ten questions: three Easy, five CFA-style exam level, and two Very difficult. The workbook therefore contains 100 questions with an exact 30/50/20 split.

| Submodule | Official scope and pages | Numerical coverage | Questions |
|---|---|---|---:|
| Foundations and One-Period Binomial | Printed pp. 81–92, PDF pp. 87–98 | No-arbitrage, expiration payoff, time value, nodes and factors, hedge ratio, replication financing, risk-neutral probability, expected payoff, put–call parity, mispricing, and reverse reconstruction | 10 |
| Two-Period European Options | Printed pp. 93–96, PDF pp. 99–102 | Recombining nodes, terminal payoffs, two-period discounting, backward induction, terminal-expectation valuation, node hedges, dynamic rebalancing, arbitrage, and reconstructed payoffs | 10 |
| American Options and Dividends | Printed pp. 97–106, PDF pp. 103–112 | Continuation versus exercise, American put premiums and hedges, non-dividend call boundary, escrow method, known dividends, dividend-adjusted trees, ex-dividend exercise, and exercise boundary | 10 |
| Interest-Rate Trees and Multiperiod Models | Printed pp. 107–109, PDF pp. 113–115 | Rates from discount factors, rate-option payoffs, equal time steps, node-specific discounting, full call/put trees, notional scaling, target notional, and uniform-discounting error | 10 |
| BSM Assumptions and Components | Printed pp. 109–116, PDF pp. 115–122 | Continuous compounding, normal symmetry, GBM-compatible positive prices, constant inputs, European exercise, zero-friction replication, d1/d2, call/put components, leveraged stock/bond positions, N(d2), parity, and arbitrage | 10 |
| BSM Equity and Currency Applications | Printed pp. 116–120, PDF pp. 122–126 | Continuous carry, dividend-adjusted stock component and parity, calls, puts, replicating shares, domestic/foreign rate convention, currency call/put premiums, notional scaling, and reverse notional | 10 |
| Black Futures Options | Printed pp. 120–122, PDF pp. 126–128 | Costless-carry futures underlying, d1, discounted futures/bond components, calls, puts, parity, multiplier, spot-versus-futures boundary, arbitrage, and target contracts | 10 |
| Interest-Rate Options, Caps, and Floors | Printed pp. 122–125, PDF pp. 128–131 | FRA underlying, annual rate and accrual scaling, advanced-settled-in-arrears timing, maturity discounting, call/put premiums, notional, caplets, floorlets, cap/floor strips, swap equivalence, and timing error | 10 |
| Swaptions | Printed pp. 126–128, PDF pp. 132–134 | Payer and receiver positions, forward swap rate, accrual period, PVA, swap/bond components, notional, parity, callable-bond decomposition, full curve valuation, and target notional | 10 |
| Greeks and Implied Volatility | Printed pp. 129–144, PDF pp. 135–150 | Delta, delta hedging, gamma and gamma risk, delta-plus-gamma approximation, theta, vega, rho, gamma-then-delta neutralization, implied-volatility comparisons, and vega-based quote changes | 10 |

## Paper-and-calculator controls

- Every requested result is one finite scalar with an explicit unit and rounding rule.
- Normal cumulative or density values are supplied whenever a BSM or Black price would otherwise require a normal-distribution lookup unavailable on a CFA calculator.
- Learners calculate d1 directly only when no normal lookup is subsequently required.
- Trees contain at most two periods and use finite backward induction with stated probabilities and discount factors.
- Implied-volatility questions use observed quotes or an explicitly stated local vega approximation; no BSM inversion is required.
- There is no learner-performed iteration, repeated guessing, optimization, simulation, calibration, or custom root finding.

## Numerical verification

`build_lm2_contingent_claims.py` performs the primary full-precision calculation from each question’s audited inputs. `verify_lm2_contingent_claims.py` independently recomputes all 100 stored answers, checks the exact per-submodule and global allocations, and performs explicit inverse or reconstruction checks on reverse-state payoffs, early-exercise boundaries, target notionals, target contract counts, hedge neutralization, and vega-based implied-volatility changes.

The deterministic renderer separately validates sequential IDs, scalar answers, answer-key parity, complete coverage mapping, exact global difficulty allocation, the specification hash, and the absence of remote dependencies.
