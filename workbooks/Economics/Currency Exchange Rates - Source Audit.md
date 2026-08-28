# Currency Exchange Rates: Understanding Equilibrium Value - Source Audit

- Sole authority: `PDF/CFAOfficial/CFA L2 ECON.pdf`
- Boundary: Economics Learning Module 1, printed pp. 3-80, PDF pp. 9-86
- Extraction: page-aware `pdftotext -layout`; teaching text, exhibits, examples, summary, practice problems, and solutions reviewed
- Numerical workbook: 100 questions; 30 Easy, 50 CFA-style exam level, 20 Very difficult
- Concept companion: 30 questions; 9 Easy, 15 CFA-style exam level, 6 Very difficult

## Module and LOS coverage

| Numerical block | Official scope covered | Printed pages | Allocation |
|---|---|---|---|
| Spot Quote Mechanics | Quote convention, bid-offer spreads, transaction sides, reciprocal quotes | 4-8 | 3 Easy / 5 CFA / 2 Very difficult |
| Cross Rates and Triangular Arbitrage | Cross-rate construction, executable sides, arbitrage routes and profits | 8-12 | 3 / 5 / 2 |
| Covered Interest Rate Parity | Spot-forward-rate relation, implied rates, covered arbitrage | 13-16, 22-25 | 3 / 5 / 2 |
| Forward Points and Broken Dates | Outrights, points, JPY scaling, linear interpolation | 13-16 | 3 / 5 / 2 |
| Forward Contract Mark-to-Market | Offsetting side, settlement cash flow, discounting, notional convention | 16-20 | 3 / 5 / 2 |
| Uncovered Interest Parity and Forecasts | Expected changes, exact forecasts, unhedged returns, forecast error | 21-28 | 3 / 5 / 2 |
| Purchasing Power Parity and Fair Value | Absolute/relative PPP, exact/approximate forms, valuation gaps | 29-32 | 3 / 5 / 2 |
| Fisher Relations and Linked Parity Conditions | Fisher effect, real-rate parity, parity chains | 32-37 | 3 / 5 / 2 |
| Carry Trades | Funding/target legs, currency risk, break-even rates, covered outcome | 37-40 | 3 / 5 / 2 |
| External Flows, Policy, and Crisis Metrics | BOP, capital flows, pass-through, monetary model, intervention and warning metrics | 40-63 | 3 / 5 / 2 |

## Learning outcome statement trace

| LOS | Required capability | Workbook coverage |
|---|---|---|
| 1 | Calculate/interpret spot or forward bid-offer spreads; explain spread drivers | Q1-Q3, Q31-Q35, Q81-Q82; C1-C2, C10, C14 |
| 2 | Identify triangular arbitrage and calculate profit | Q4-Q6, Q36-Q40, Q83-Q84; C11, C25 |
| 3 | Explain spot/forward rates and calculate forward premium or discount | Q8, Q10-Q12, Q46-Q50, Q87-Q88; C3, C12 |
| 4 | Calculate forward-contract mark-to-market value | Q13-Q15, Q51-Q55, Q89-Q90; C13, C26 |
| 5 | Explain covered/uncovered parity, forward parity, PPP, and international Fisher effect | Q7, Q9, Q16-Q24, Q41-Q45, Q56-Q70, Q85-Q96; C4-C5, C8, C15-C17 |
| 6 | Describe relations among parity conditions | Q66-Q70, Q95-Q96; C17, C28 |
| 7 | Evaluate current spot, forward, PPP, and UIP forecasts | Q17-Q18, Q20-Q21, Q56-Q60, Q62-Q63, Q91, Q93-Q94; C8, C15, C17, C27 |
| 8 | Explain approaches to long-run exchange-rate fair value | Q19-Q21, Q61-Q65, Q93-Q94; C5, C15, C19, C27 |
| 9 | Describe carry trades, link to UIP, and calculate profit | Q25-Q27, Q71-Q75, Q97-Q98; C7, C18, C28 |
| 10 | Explain balance-of-payments flow effects | Q28, Q80; C6, C19 |
| 11 | Explain monetary- and fiscal-policy effects | Q30, Q78; C9, C20-C21 |
| 12 | Describe intervention/capital-control objectives and effectiveness | C22-C23, C30 |
| 13 | Describe currency-crisis warning signs | Q29, Q76-Q77, Q79, Q99-Q100; C24, C29 |

## Numerical coverage ledger

| Q | Coverage ID | Block | Difficulty | Source | Edge |
|---|---|---|---|---|---|
| 1 | spot-spread-pips-eur | Spot Quote Mechanics | Easy | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 2 | spot-sell-base | Spot Quote Mechanics | Easy | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 3 | spot-buy-base | Spot Quote Mechanics | Easy | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 4 | cross-multiply-bid | Cross Rates and Triangular Arbitrage | Easy | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 5 | cross-multiply-offer | Cross Rates and Triangular Arbitrage | Easy | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 6 | cross-divide-bid | Cross Rates and Triangular Arbitrage | Easy | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 7 | cirp-basic-forward | Covered Interest Rate Parity | Easy | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 8 | cirp-forward-premium | Covered Interest Rate Parity | Easy | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 9 | cirp-price-rate | Covered Interest Rate Parity | Easy | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 10 | points-basic | Forward Points and Broken Dates | Easy | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 11 | outright-from-points | Forward Points and Broken Dates | Easy | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 12 | jpy-points | Forward Points and Broken Dates | Easy | LM1 printed pp. 13-16, PDF pp. 19-22 | Yes |
| 13 | mtm-long-basic | Forward Contract Mark-to-Market | Easy | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 14 | mtm-short-basic | Forward Contract Mark-to-Market | Easy | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 15 | mtm-long-discounted | Forward Contract Mark-to-Market | Easy | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 16 | uip-change-basic | Uncovered Interest Parity and Forecasts | Easy | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 17 | uip-exact-spot | Uncovered Interest Parity and Forecasts | Easy | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 18 | forecast-from-change | Uncovered Interest Parity and Forecasts | Easy | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 19 | absolute-ppp | Purchasing Power Parity and Fair Value | Easy | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 20 | relative-ppp-approx | Purchasing Power Parity and Fair Value | Easy | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 21 | relative-ppp-exact | Purchasing Power Parity and Fair Value | Easy | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 22 | fisher-real-basic | Fisher Relations and Linked Parity Conditions | Easy | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 23 | fisher-nominal | Fisher Relations and Linked Parity Conditions | Easy | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 24 | exact-real-rate | Fisher Relations and Linked Parity Conditions | Easy | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 25 | carry-profit-basic | Carry Trades | Easy | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 26 | carry-return-basic | Carry Trades | Easy | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 27 | carry-breakeven | Carry Trades | Easy | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 28 | bop-offset | External Flows, Policy, and Crisis Metrics | Easy | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 29 | reserve-months | External Flows, Policy, and Crisis Metrics | Easy | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 30 | pass-through | External Flows, Policy, and Crisis Metrics | Easy | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 31 | spot-reciprocal-bid | Spot Quote Mechanics | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 32 | spot-reciprocal-offer | Spot Quote Mechanics | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 33 | spot-percent-spread | Spot Quote Mechanics | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 34 | spot-jpy-pips | Spot Quote Mechanics | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 | Yes |
| 35 | spot-roundtrip-loss | Spot Quote Mechanics | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 | No |
| 36 | cross-divide-offer | Cross Rates and Triangular Arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 37 | triangle-profit-usd | Cross Rates and Triangular Arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 38 | triangle-return-eur | Cross Rates and Triangular Arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 39 | cross-gap-pips | Cross Rates and Triangular Arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 40 | max-noarb-cross-offer | Cross Rates and Triangular Arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 41 | cirp-base-rate | Covered Interest Rate Parity | CFA-style exam level | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 42 | cirp-45-day | Covered Interest Rate Parity | CFA-style exam level | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 43 | cirp-365-basis | Covered Interest Rate Parity | CFA-style exam level | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | Yes |
| 44 | cash-carry-profit | Covered Interest Rate Parity | CFA-style exam level | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 45 | reverse-carry-profit | Covered Interest Rate Parity | CFA-style exam level | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 46 | interpolate-points-75 | Forward Points and Broken Dates | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 47 | broken-outright | Forward Points and Broken Dates | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 48 | negative-point-interpolation | Forward Points and Broken Dates | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 | Yes |
| 49 | annualized-point-premium | Forward Points and Broken Dates | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 50 | recover-broken-days | Forward Points and Broken Dates | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 51 | mtm-long-allin | Forward Contract Mark-to-Market | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 52 | mtm-short-allin | Forward Contract Mark-to-Market | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 | Yes |
| 53 | mtm-negative-long | Forward Contract Mark-to-Market | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 | Yes |
| 54 | mtm-price-notional | Forward Contract Mark-to-Market | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 | Yes |
| 55 | mtm-recover-offset | Forward Contract Mark-to-Market | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 56 | unhedged-base-return | Uncovered Interest Parity and Forecasts | CFA-style exam level | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 57 | unhedged-price-return | Uncovered Interest Parity and Forecasts | CFA-style exam level | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 58 | uip-rate-from-forecast | Uncovered Interest Parity and Forecasts | CFA-style exam level | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 59 | forecast-error | Uncovered Interest Parity and Forecasts | CFA-style exam level | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 60 | spot-versus-forward-forecast | Uncovered Interest Parity and Forecasts | CFA-style exam level | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 61 | ppp-overvaluation | Purchasing Power Parity and Fair Value | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 62 | ppp-two-year | Purchasing Power Parity and Fair Value | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 63 | ppp-recover-inflation | Purchasing Power Parity and Fair Value | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 64 | absolute-ppp-domestic-price | Purchasing Power Parity and Fair Value | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 65 | law-one-price-gap | Purchasing Power Parity and Fair Value | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 | Yes |
| 66 | real-rate-differential | Fisher Relations and Linked Parity Conditions | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 67 | parity-gap-bp | Fisher Relations and Linked Parity Conditions | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 68 | inflation-diff-forward | Fisher Relations and Linked Parity Conditions | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 69 | linked-forward-ppp | Fisher Relations and Linked Parity Conditions | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 70 | exact-vs-approx-real | Fisher Relations and Linked Parity Conditions | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 71 | carry-six-month | Carry Trades | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 72 | carry-negative | Carry Trades | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 | Yes |
| 73 | carry-max-depreciation | Carry Trades | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 74 | carry-target-rate | Carry Trades | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 75 | carry-forward-hedged | Carry Trades | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 | Yes |
| 76 | m2-reserves | External Flows, Policy, and Crisis Metrics | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 77 | terms-trade | External Flows, Policy, and Crisis Metrics | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 78 | money-model | External Flows, Policy, and Crisis Metrics | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 79 | external-debt-gdp | External Flows, Policy, and Crisis Metrics | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 80 | current-account-gdp | External Flows, Policy, and Crisis Metrics | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 81 | spot-reconstruct-offer | Spot Quote Mechanics | Very difficult | LM1 printed pp. 4-8, PDF pp. 10-14 | Yes |
| 82 | spot-dealer-markup | Spot Quote Mechanics | Very difficult | LM1 printed pp. 4-8, PDF pp. 10-14 | Yes |
| 83 | triangle-reverse-route | Cross Rates and Triangular Arbitrage | Very difficult | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 84 | triangle-four-step-return | Cross Rates and Triangular Arbitrage | Very difficult | LM1 printed pp. 8-12, PDF pp. 14-18 | No |
| 85 | cirp-reverse-spot | Covered Interest Rate Parity | Very difficult | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | Yes |
| 86 | cirp-arb-profit-large | Covered Interest Rate Parity | Very difficult | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 | No |
| 87 | two-stage-broken-outright | Forward Points and Broken Dates | Very difficult | LM1 printed pp. 13-16, PDF pp. 19-22 | Yes |
| 88 | reverse-interpolation-dense | Forward Points and Broken Dates | Very difficult | LM1 printed pp. 13-16, PDF pp. 19-22 | No |
| 89 | mtm-broken-date-long | Forward Contract Mark-to-Market | Very difficult | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 90 | mtm-broken-date-short | Forward Contract Mark-to-Market | Very difficult | LM1 printed pp. 16-20, PDF pp. 22-26 | No |
| 91 | uip-multiyear-exact | Uncovered Interest Parity and Forecasts | Very difficult | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 92 | uip-return-gap | Uncovered Interest Parity and Forecasts | Very difficult | LM1 printed pp. 21-28, PDF pp. 27-34 | No |
| 93 | ppp-reverse-base-year | Purchasing Power Parity and Fair Value | Very difficult | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 94 | ppp-comparison-gap | Purchasing Power Parity and Fair Value | Very difficult | LM1 printed pp. 29-32, PDF pp. 35-38 | No |
| 95 | linked-parity-three-year | Fisher Relations and Linked Parity Conditions | Very difficult | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 96 | reverse-linked-inflation | Fisher Relations and Linked Parity Conditions | Very difficult | LM1 printed pp. 32-37, PDF pp. 38-43 | No |
| 97 | carry-two-period | Carry Trades | Very difficult | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 98 | carry-reverse-breakeven | Carry Trades | Very difficult | LM1 printed pp. 37-40, PDF pp. 43-46 | No |
| 99 | reserve-decline | External Flows, Policy, and Crisis Metrics | Very difficult | LM1 printed pp. 40-63, PDF pp. 46-69 | No |
| 100 | m2-reserve-deterioration | External Flows, Policy, and Crisis Metrics | Very difficult | LM1 printed pp. 40-63, PDF pp. 46-69 | Yes |

## Conceptual coverage ledger

| C | Topic | Difficulty | Source |
|---|---|---|---|
| C1 | Quote convention | Easy | LM1 printed pp. 4-8, PDF pp. 10-14 |
| C2 | Bid and offer | Easy | LM1 printed pp. 4-8, PDF pp. 10-14 |
| C3 | Forward premium | Easy | LM1 printed pp. 13-16, PDF pp. 19-22 |
| C4 | CIRP | Easy | LM1 printed pp. 13-16 and 22-25, PDF pp. 19-22 and 28-31 |
| C5 | Absolute PPP | Easy | LM1 printed pp. 29-32, PDF pp. 35-38 |
| C6 | Balance of payments | Easy | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C7 | Carry trade | Easy | LM1 printed pp. 37-40, PDF pp. 43-46 |
| C8 | UIP | Easy | LM1 printed pp. 21-28, PDF pp. 27-34 |
| C9 | Pass-through | Easy | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C10 | Reciprocal spreads | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 |
| C11 | Triangular arbitrage | CFA-style exam level | LM1 printed pp. 8-12, PDF pp. 14-18 |
| C12 | Broken-date forwards | CFA-style exam level | LM1 printed pp. 13-16, PDF pp. 19-22 |
| C13 | Forward valuation | CFA-style exam level | LM1 printed pp. 16-20, PDF pp. 22-26 |
| C14 | Bid-offer spread drivers | CFA-style exam level | LM1 printed pp. 4-8, PDF pp. 10-14 |
| C15 | Relative PPP | CFA-style exam level | LM1 printed pp. 29-32, PDF pp. 35-38 |
| C16 | Fisher relation | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 |
| C17 | Parity links | CFA-style exam level | LM1 printed pp. 32-37, PDF pp. 38-43 |
| C18 | Carry-trade risk | CFA-style exam level | LM1 printed pp. 37-40, PDF pp. 43-46 |
| C19 | Capital flows | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C20 | Monetary model | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C21 | Fiscal-monetary mix | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C22 | Intervention | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C23 | Capital controls | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C24 | Crisis warning | CFA-style exam level | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C25 | Quote-side arbitrage | Very difficult | LM1 printed pp. 8-12, PDF pp. 14-18 |
| C26 | Forward MTM currency | Very difficult | LM1 printed pp. 16-20, PDF pp. 22-26 |
| C27 | PPP horizon | Very difficult | LM1 printed pp. 29-32, PDF pp. 35-38 |
| C28 | Carry and CIRP | Very difficult | LM1 printed pp. 37-40, PDF pp. 43-46 |
| C29 | Crisis regime | Very difficult | LM1 printed pp. 40-63, PDF pp. 46-69 |
| C30 | Policy constraint | Very difficult | LM1 printed pp. 40-63, PDF pp. 46-69 |

## Source-fidelity and solvability decisions

- Every numerical item requests one finite scalar and states its sign/unit and rounding convention.
- Purely qualitative material is tested in the separate concept companion; it is never encoded as an arbitrary number.
- All reverse questions have closed-form solutions. No item requires iteration, calibration, optimization, simulation, or trial-and-guess.
- Forward valuation uses the executable offsetting side and discounts only the price-currency settlement difference.
- Broken-date forward points are interpolated directly, not annualized before interpolation.
- The source's internally inconsistent carry-trade worked choice/arithmetic on printed pp. 39-40 was not reproduced; original scenarios follow the governing transaction cash flows and are independently verified.
- Questions are original and do not copy official examples or end-of-module questions.
