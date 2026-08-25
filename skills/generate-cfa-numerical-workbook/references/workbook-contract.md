# Workbook specification and HTML contract

The bundled renderer accepts UTF-8 JSON and emits one self-contained HTML file. It uses only the Python standard library.

## Specification shape

```json
{
  "title": "Fixed Income LM1 - Numerical Workbook",
  "subtitle": "Original numerical practice | Learning Module 1: Example Module",
  "disclaimer": "Not official CFA Institute material. Questions are original and numerically validated.",
  "source": {
    "file": "PDF/CFAOfficial/example.pdf",
    "module": "Learning Module 1: Example Module"
  },
  "coverage": [
    {
      "id": "LOS-a-spot-rate",
      "topic": "Discount factor from a spot rate",
      "source_ref": "LM1, printed p. 12, PDF p. 22",
      "edge": false
    }
  ],
  "questions": [
    {
      "id": 1,
      "title": "Discount factor from a spot rate",
      "difficulty": "Easy",
      "coverage_ids": ["LOS-a-spot-rate"],
      "source_ref": "LM1, printed p. 12, PDF p. 22",
      "stem": "A default-risk-free zero-coupon bond pays 1.0000 at the end of Year 4. The four-year annual spot rate is 5.75%. Calculate the four-year discount factor.",
      "exhibit": null,
      "rounding": "Round to 4 decimal places.",
      "answer": {
        "value": 0.7996,
        "decimals": 4,
        "unit": ""
      },
      "verification": {
        "computed": 0.7996237446,
        "method": "Python: 1 / (1 + 0.0575) ** 4"
      },
      "layout": "half",
      "working_lines": 10
    }
  ]
}
```

The example is deliberately incomplete as a workbook: a valid final specification must contain a multiple of 10 questions and the exact 30/50/20 difficulty allocation.

## Required top-level fields

- `title`, `subtitle`, and `disclaimer`: non-empty plain text. Use “original” and avoid implying CFA Institute authorship or endorsement.
- `source.file` and `source.module`: private audit metadata. The renderer does not print the source path.
- `coverage`: non-empty rows with unique `id`, descriptive `topic`, non-empty `source_ref`, and boolean `edge`.
- `questions`: ordered question objects. IDs must be consecutive from 1.

## Question fields

- `title`: short topic label.
- `difficulty`: exactly `Easy`, `CFA-style exam level`, or `Very difficult`.
- `coverage_ids`: one or more valid coverage IDs. Every coverage row must appear in at least one question.
- `source_ref`: exact private page citation for the item's governing rule.
- `stem`: plain text with every required input and exactly one requested scalar.
- `exhibit`: either `null` or `{ "headers": ["..."], "rows": [["..."]] }`. Rows must match the header width.
- `rounding`: explicit reporting precision and, when useful, sign convention.
- `answer.value`: finite JSON number in the same scale requested from the learner. For a requested percent, store `5.35`, not `0.0535`; for requested basis points, store the bp number.
- `answer.decimals`: integer from 0 through 8.
- `answer.unit`: short display suffix such as `%`, `bp`, `years`, or the conventional basis `per 100 par`. Digits are accepted only in a `per N par` basis; this is a unit basis, not a second requested result.
- `verification.computed`: full-precision finite Python result in the same scale as `answer.value`. The renderer requires it to round to the stored answer.
- `verification.method`: concise description of the independently executed Python calculation. It is audit metadata and is not printed.
- `layout`: `half` for the normal two-per-page layout or `full` for one dense question per page.
- `working_lines`: optional integer. Defaults are 10 for `half` and 24 for `full`; permitted range is 4 through 30.

Do not put HTML in user-facing fields. The renderer escapes all text. Do not place solutions, formulas that disclose the answer, citations, or verification metadata on question pages.

## Exact allocation and count

The renderer rejects a question count not divisible by 10 and checks the exact counts:

- Easy: `0.30 * N`
- CFA-style exam level: `0.50 * N`
- Very difficult: `0.20 * N`

Order questions from Easy to CFA-style to Very difficult unless a different pedagogical sequence is specifically justified. The validator checks counts, not ordering.

## Answer formatting

The renderer formats `answer.value` to exactly `answer.decimals`, using conventional half-up decimal rounding and thousands separators. It then appends `answer.unit`. The answer key contains only question number, difficulty, topic, and final numeric answer—no workings or solutions.

## Print contract

The output is a standalone file: inline CSS, no JavaScript execution, no remote fonts, images, stylesheets, or network dependencies. Print at A4, 100% scale, with browser headers and footers disabled. Each generated `.sheet` is one intended A4 page. Half-layout questions are paired; full-layout questions occupy their own page. Answer-key rows are paginated in chunks.

Static validation cannot detect browser-specific font metrics or printer margins. Print-preview inspection is mandatory before claiming PDF readiness.
