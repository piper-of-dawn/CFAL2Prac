# Source and numerical audit

Use this audit for every workbook. Keep the detailed ledger private unless the user asks for it.

## 1. Lock the source boundary

Record the source filename, learning-module title, LOS list, printed-page range, PDF-page range, edition when visible, and extraction method. Page-aware extraction is required: preserve page markers when using `pdftotext`, OCR, or another extraction path.

The named learning module is the only authority for formulas, definitions, conventions, exceptions, and scope. Prior knowledge can help locate material but cannot support a published question. Do not blend adjacent modules or other CFA levels. Do not use prep-provider notes when an official module is provided.

## 2. Build the module map

Read the entire module, including exhibits, examples, captions, callouts, footnotes, end matter, and edge conditions. Create one row for each testable numerical primitive or boundary:

| Coverage ID | LOS | Subsection | Primitive or edge condition | Source page | Numeric quantity available? | Planned question IDs |
|---|---|---|---|---|---|---|

Mark a row as an edge topic when it covers an exception, limiting case, timing nuance, sign convention, cap/floor, embedded optionality boundary, accounting treatment boundary, or other easy-to-miss condition. Every row must map to at least one meaningful scalar numerical application. A qualitative rule can be tested through a sourced numerical consequence when the module supports one, but never through an invented numeric code or arbitrary proxy. If no faithful numerical application exists for a row, stop and report that the all-topics and numeric-only requirements conflict for that exact topic.

Choose the smallest multiple of 10 large enough to cover all rows with appropriate depth. One question can cover multiple tightly related rows only when it still has one unambiguous scalar answer. Do not compress unrelated topics into one item merely to reduce the count.

## 3. Calibrate difficulty

- **Easy (30%)**: direct recognition and application of one sourced relation, generally one or two clean calculator steps. “Very easy” items belong in this bucket.
- **CFA-style exam level (50%)**: realistic exam-level data selection and two to four linked, source-backed steps. Use relevant distractor-like information sparingly, but the final response remains numeric rather than multiple choice.
- **Very difficult (20%)**: a reverse problem, boundary case, comparison collapsed to one requested difference, or several linked finite steps. It remains solvable with paper and a CFA calculator and uses no method beyond the module.

Very difficult does not mean tedious, underspecified, or dependent on trial-and-guess. A clean finite tree may qualify; a spread calibration requiring a custom numerical solver does not.

## 4. Ledger each question

Before drafting prose, record:

- coverage IDs and exact source references;
- the source-backed rule, formula, and convention;
- all intended stem inputs, including timing and units;
- a symbolic solution path;
- expected answer magnitude, sign, unit, and rounding;
- why the assigned difficulty is justified;
- the allowed CFA-calculator workflow;
- an independent Python calculation and, for high-risk items, an inverse or second-method check.

Audit every stem sentence against this ledger. Remove unsupported causal claims and conditions. Verify that values are realistic enough to avoid accidental domain violations, while not claiming market realism the source does not establish.

## 5. Numerical verification

Write a workbook-specific Python file or notebook cell that computes every answer from the stated inputs. Use full-precision intermediate values and round only at the end. It must fail loudly on a mismatch and print an itemized result.

For each item check:

1. the formula and convention match the source;
2. every Python input appears in the stem and every material stem input is used;
3. the computed scalar matches `answer.value` at `answer.decimals`;
4. unit conversion, percent/basis-point scaling, and sign are correct;
5. an inverse or reconstruction check passes when applicable;
6. early rounding does not change the published answer;
7. the solution requires no forbidden iterative or guessing method.

The structural renderer only confirms that `verification.computed` rounds to the stored answer. Human source-ledger review and the actually executed Python calculation establish semantic correctness.

## 6. Final source-fidelity pass

Read the generated question pages without the private ledger. Confirm that each item is self-contained, asks for one numeric scalar, contains no answer leakage, and can be solved exactly as stated. Then trace every item back to its coverage row and source page. Any unsupported or ambiguous item is removed—not patched with an assumption.
