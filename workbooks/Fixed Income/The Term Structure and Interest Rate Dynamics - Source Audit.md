# The Term Structure and Interest Rate Dynamics - Source Audit

- Sole authority: `PDF/CFAOfficial/CFA L2 FI.pdf`
- Boundary: Learning Module 1, printed pp. 3-67, PDF pp. 11-75
- Extraction: page-aware `pdftotext -layout`; teaching text, exhibits, examples, summary, practice problems, and solutions reviewed
- Numerical workbook: 40 questions; 12 Easy, 20 CFA-style exam level, 8 Very difficult
- Concept companion: 20 questions; 6 Easy, 10 CFA-style exam level, 4 Very difficult

## Official module map

| Section | LOS coverage | Printed pages | Numerical assignment | Concept assignment |
|---|---|---|---|---|
| 1. Spot rates, forward rates, and forward-rate model | Spot/forward/YTM relationships; bootstrapping | 4-13 | Q1-Q3, Q13-Q17, Q33-Q34 | C1-C2 |
| 2. YTM in relation to spot and forward rates | YTM, expected and realized returns, forward-price evolution | 14-17 | Q6, Q16, Q22, Q35 | C7-C8 |
| 3. Active bond portfolio management | Forward-curve assumptions and roll down | 18-22 | Q4-Q5, Q18-Q21, Q36 | C8-C9 |
| 4. Swap rate curve | Construction, benchmark choice, institutional use | 23-26 | Q7, Q25, Q37 | C3, C10 |
| 5. Swap spread and spread quotation | Swap/I/Z/TED/MRR-OIS spreads and price quotation | 26-30 | Q8-Q9, Q23-Q27, Q38 | C4, C11 |
| 6. Traditional term-structure theories | Expectations, liquidity preference, segmented markets, preferred habitat | 30-34 | Numerical incompatibility; handled separately | C12-C14, C17-C18 |
| 7. Yield curve factor models | Level, steepness, curvature and shaping risk | 35-38 | Q28-Q31, Q39-Q40 | C5, C15 |
| 8. Maturity structure of volatilities | Volatility annualization, duration and key-rate risk | 38-42 | Q10, Q12, Q28-Q31, Q39-Q40 | C15-C16 |
| 9. Macroeconomic rate views | Bond risk premium, policy, inflation, growth, supply/demand and trades | 42-47 | Q11, Q32 | C6, C19-C20 |

## Edge-condition audit

| Edge or boundary | Artifact coverage |
|---|---|
| Flat, upward, and downward curves alter spot/forward ordering | Q13-Q15; C1 |
| Spot rates may be negative and discount factors may exceed one | Covered conceptually through curve mechanics; calculations accept signed rates |
| Forward prices change only when realized spot evolution differs from the original forward curve | Q18, Q22; C8 |
| Original YTM is realized only with full payment, maturity holding, and coupon reinvestment at YTM | Q6, Q35; C7 |
| Roll down depends on an upward-sloping curve remaining unchanged and remains exposed to rate increases | Q21, Q36; C9 |
| Swap curve is a par curve and benchmark choice depends on market/institutional exposure | Q7, Q25, Q37; C3, C10 |
| Swap spreads can be negative despite the usual government-credit intuition | Q8; C11 |
| I-spread requires interpolation when exact maturity is absent | Q23, Q38 |
| Z-spread prices option-free cash flows; solving an unknown Z-spread would require forbidden iteration | Q26 uses a supplied spread |
| TED and MRR-OIS use distinct risk-free/minimal-risk comparators; SOFR reflects secured funding conditions | Q9, Q24; C4 |
| Preferred-habitat premiums need not increase monotonically with maturity; targeted QE changes a habitat | C14, C18 |
| Effective duration does not capture shaping risk by itself | Q12, Q29; C15 |
| Short rates can be more yield-volatile while long bonds remain more price-sensitive because of duration | Q10, Q28; C16 |
| Bearish flattening, bullish steepening, and flight-to-quality bullish flattening have different causes and trades | C19-C20 |

## Numerical coverage

| ID | Block | Topic | Difficulty | Source | Edge |
|---|---|---|---|---|---|
| 1 | Spot, Forward, and Par Curves | Discount factor | Easy | LM1 printed pp. 4-5, PDF pp. 12-13 | No |
| 2 | Spot, Forward, and Par Curves | Spot rate from price | Easy | LM1 printed pp. 4-5, PDF pp. 12-13 | No |
| 3 | Spot, Forward, and Par Curves | Forward price from discount factors | Easy | LM1 printed pp. 5-7, PDF pp. 13-15 | No |
| 4 | Returns and Active Management | One-period zero-coupon return | Easy | LM1 printed pp. 18-20, PDF pp. 26-28 | No |
| 5 | Returns and Active Management | Zero-coupon holding-period return | Easy | LM1 printed pp. 18-20, PDF pp. 26-28 | No |
| 6 | Returns and Active Management | Realized return with reinvestment | Easy | LM1 printed pp. 14-16, PDF pp. 22-24 | No |
| 7 | Swap Curves and Spread Pricing | Par swap fixed rate | Easy | LM1 printed pp. 25-26, PDF pp. 33-34 | No |
| 8 | Swap Curves and Spread Pricing | Swap spread | Easy | LM1 printed pp. 26-30, PDF pp. 34-38 | No |
| 9 | Swap Curves and Spread Pricing | TED spread | Easy | LM1 printed pp. 29-30, PDF pp. 37-38 | No |
| 10 | Volatility, Factor Risk, and Rate Views | Annualized yield volatility | Easy | LM1 printed pp. 38-39, PDF pp. 46-47 | No |
| 11 | Volatility, Factor Risk, and Rate Views | Bond risk premium | Easy | LM1 printed pp. 42-43, PDF pp. 50-51 | No |
| 12 | Volatility, Factor Risk, and Rate Views | Portfolio effective duration | Easy | LM1 printed pp. 39-41, PDF pp. 47-49 | No |
| 13 | Spot, Forward, and Par Curves | One-year forward rate | CFA-style exam level | LM1 printed pp. 7-10, PDF pp. 15-18 | No |
| 14 | Spot, Forward, and Par Curves | Multi-year forward rate | CFA-style exam level | LM1 printed pp. 7-10, PDF pp. 15-18 | No |
| 15 | Spot, Forward, and Par Curves | Spot rate from forward rates | CFA-style exam level | LM1 printed pp. 8-10, PDF pp. 16-18 | No |
| 16 | Spot, Forward, and Par Curves | Coupon bond price from spot rates | CFA-style exam level | LM1 printed pp. 14-16, PDF pp. 22-24 | No |
| 17 | Spot, Forward, and Par Curves | Bootstrap a spot rate | CFA-style exam level | LM1 printed pp. 11-13, PDF pp. 19-21 | No |
| 18 | Returns and Active Management | Return when forwards are realized | CFA-style exam level | LM1 printed pp. 18-20, PDF pp. 26-28 | No |
| 19 | Returns and Active Management | Active view on future spot rates | CFA-style exam level | LM1 printed pp. 18-20, PDF pp. 26-28 | No |
| 20 | Returns and Active Management | Coupon-bond holding-period return | CFA-style exam level | LM1 printed pp. 18-22, PDF pp. 26-30 | No |
| 21 | Returns and Active Management | Roll down an unchanged curve | CFA-style exam level | LM1 printed pp. 20-22, PDF pp. 28-30 | No |
| 22 | Returns and Active Management | Forward-price evolution | CFA-style exam level | LM1 printed pp. 17-18, PDF pp. 25-26 | Yes |
| 23 | Swap Curves and Spread Pricing | Interpolated spread | CFA-style exam level | LM1 printed pp. 26-29, PDF pp. 34-37 | No |
| 24 | Swap Curves and Spread Pricing | MRR-OIS spread | CFA-style exam level | LM1 printed pp. 29-30, PDF pp. 37-38 | No |
| 25 | Swap Curves and Spread Pricing | Funding cost after swaps | CFA-style exam level | LM1 printed pp. 24-25, PDF pp. 32-33 | No |
| 26 | Swap Curves and Spread Pricing | Price from a Z-spread | CFA-style exam level | LM1 printed pp. 28-29, PDF pp. 36-37 | No |
| 27 | Swap Curves and Spread Pricing | Clean price from invoice price | CFA-style exam level | LM1 printed pp. 27-29, PDF pp. 35-37 | No |
| 28 | Volatility, Factor Risk, and Rate Views | Key-rate duration price effect | CFA-style exam level | LM1 printed pp. 39-41, PDF pp. 47-49 | No |
| 29 | Volatility, Factor Risk, and Rate Views | Effective duration from key rates | CFA-style exam level | LM1 printed pp. 39-41, PDF pp. 47-49 | No |
| 30 | Volatility, Factor Risk, and Rate Views | Level, steepness, and curvature | CFA-style exam level | LM1 printed pp. 40-42, PDF pp. 48-50 | No |
| 31 | Volatility, Factor Risk, and Rate Views | Steepness sensitivity | CFA-style exam level | LM1 printed pp. 40-42, PDF pp. 48-50 | No |
| 32 | Volatility, Factor Risk, and Rate Views | Macroeconomic yield attribution | CFA-style exam level | LM1 printed pp. 42-43, PDF pp. 50-51 | No |
| 33 | Spot, Forward, and Par Curves | Reverse bootstrap | Very difficult | LM1 printed pp. 11-13, PDF pp. 19-21 | Yes |
| 34 | Spot, Forward, and Par Curves | Bootstrap and derive a forward rate | Very difficult | LM1 printed pp. 7-13, PDF pp. 15-21 | No |
| 35 | Returns and Active Management | Multi-coupon realized return | Very difficult | LM1 printed pp. 14-16, PDF pp. 22-24 | No |
| 36 | Returns and Active Management | Roll-down excess return | Very difficult | LM1 printed pp. 20-22, PDF pp. 28-30 | No |
| 37 | Swap Curves and Spread Pricing | Recover a discount factor | Very difficult | LM1 printed pp. 25-26, PDF pp. 33-34 | Yes |
| 38 | Swap Curves and Spread Pricing | Interpolated spread bond price | Very difficult | LM1 printed pp. 27-29, PDF pp. 35-37 | No |
| 39 | Volatility, Factor Risk, and Rate Views | Infer a missing key-rate move | Very difficult | LM1 printed pp. 39-41, PDF pp. 47-49 | Yes |
| 40 | Volatility, Factor Risk, and Rate Views | Infer a curvature factor move | Very difficult | LM1 printed pp. 40-42, PDF pp. 48-50 | Yes |

## Conceptual coverage

| ID | Topic | Difficulty | Source |
|---|---|---|---|
| C1 | Spot and forward curves | Easy | LM1 printed pp. 4-10, PDF pp. 12-18 |
| C2 | Bootstrapping order | Easy | LM1 printed pp. 11-13, PDF pp. 19-21 |
| C3 | Swap fixed rate | Easy | LM1 printed pp. 23-26, PDF pp. 31-34 |
| C4 | TED spread interpretation | Easy | LM1 printed pp. 29-30, PDF pp. 37-38 |
| C5 | Yield-curve level factor | Easy | LM1 printed pp. 35-38, PDF pp. 43-46 |
| C6 | Bond risk premium | Easy | LM1 printed pp. 42-43, PDF pp. 50-51 |
| C7 | Expected versus realized return | CFA-style exam level | LM1 printed pp. 14-16, PDF pp. 22-24 |
| C8 | Active forward-curve view | CFA-style exam level | LM1 printed pp. 17-20, PDF pp. 25-28 |
| C9 | Roll-down strategy | CFA-style exam level | LM1 printed pp. 20-22, PDF pp. 28-30 |
| C10 | Swap benchmark selection | CFA-style exam level | LM1 printed pp. 23-25, PDF pp. 31-33 |
| C11 | Negative swap spread | CFA-style exam level | LM1 printed pp. 26-30, PDF pp. 34-38 |
| C12 | Liquidity preference theory | CFA-style exam level | LM1 printed pp. 30-32, PDF pp. 38-40 |
| C13 | Segmented markets | CFA-style exam level | LM1 printed p. 32, PDF p. 40 |
| C14 | Preferred habitat | CFA-style exam level | LM1 printed pp. 32-34, PDF pp. 40-42 |
| C15 | Shaping risk | CFA-style exam level | LM1 printed pp. 35-41, PDF pp. 43-49 |
| C16 | Volatility drivers | CFA-style exam level | LM1 printed pp. 38-39, PDF pp. 46-47 |
| C17 | Local expectations theory | Very difficult | LM1 printed pp. 30-31, PDF pp. 38-39 |
| C18 | Preferred habitat and QE | Very difficult | LM1 printed pp. 32-34, PDF pp. 40-42 |
| C19 | Monetary policy and curve shape | Very difficult | LM1 printed pp. 42-45, PDF pp. 50-53 |
| C20 | Flight to quality | Very difficult | LM1 printed pp. 44-45, PDF pp. 52-53 |

## Scope decisions

- The numerical workbook contains only meaningful scalar applications. Purely qualitative rules are tested in the separate concept companion; no qualitative answer is encoded as an arbitrary number.
- Z-spread is supplied when bond price is requested. No question requires spread calibration or root-finding.
- All questions state annual compounding or payment frequency, timing, units, and rounding. Standard CFA calculator TVM use is allowed; learner iteration, optimization, simulation, and trial-and-guess are excluded.
- Questions are original and do not reproduce official examples or end-of-module problems.
