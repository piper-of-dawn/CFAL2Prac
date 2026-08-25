---
name: generate-cfa-numerical-workbook
description: Create source-locked CFA numerical-question workbooks as self-contained A4 HTML files with exact difficulty allocation, paper-and-CFA-calculator solvability, Python-verified scalar answers, full learning-module coverage, working space, and a removable answer key. Use when generating or auditing a printable numerical workbook from a provided CFA learning module; do not use for ordinary multiple-choice question banks.
---

# Generate CFA Numerical Workbook

Produce an original, monochrome HTML workbook that opens locally in a browser and prints cleanly to A4/PDF. Match the visual grammar of the reference workbooks in `~/Downloads/CFA`: question cards, generous ruled working space, two ordinary questions per page, a full page for dense questions, page headers/footers, and a final numeric-answer key.

## Before drafting

1. Identify the exact provided learning-module source. Treat it as the sole content authority. In this checkout, prefer `PDF/CFAOfficial/` only when the user has not named another source; never use `PDF/Schweser/` as authority.
2. Read [references/source-and-numerical-audit.md](references/source-and-numerical-audit.md) completely. Build the private module map and coverage matrix before choosing the question count.
3. Read [references/workbook-contract.md](references/workbook-contract.md) completely before creating the workbook specification.

If the module boundary is unclear, the source is unreadable, or a topic cannot support a meaningful scalar numerical question without inventing a rule, stop and report that exact gap. Never encode a qualitative answer as an arbitrary number merely to satisfy the format.

## Non-negotiable question rules

- Every question has exactly one finite scalar numeric answer. A unit, sign, and rounding rule may accompany it. Do not ask for a list, range, multiple outputs, selection, explanation, or a qualitative label encoded as a number.
- Cover every in-scope LOS, subsection, formula, application, exception, and edge condition. Each must receive at least one meaningful, source-faithful scalar numerical application; central topics may receive several. If even one topic cannot support such an application without invention, report the incompatibility instead of silently excluding it.
- Choose the smallest adequate question count that permits full coverage and an exact **30% Easy, 50% CFA-style exam level, 20% Very difficult** allocation. Therefore choose a multiple of 10. If a later request fixes a non-multiple-of-10 count, explain that the exact split is impossible and obtain permission for a compatible count; never silently approximate the percentages.
- Keep every solution feasible with paper and an approved CFA calculator. Standard calculator worksheets and finite backward induction are allowed only as a direct key sequence with no learner-supplied guess or repeated refinement. Learner-performed iteration, trial-and-error, repeated guessing, numerical optimization, simulation, calibration, and custom root-finding are forbidden.
- Difficulty must come from source-backed reasoning, selecting inputs, reversals, boundary conditions, or linked finite steps—not from missing assumptions, excessive arithmetic, obscure trivia, or out-of-scope machinery.
- State all inputs, timing conventions, compounding conventions, signs, units, and rounding instructions. Make the requested scalar unambiguous.
- Questions must be original paraphrases. Never copy long source passages, end-of-reading questions, or examples with only the numbers changed.

## Correctness gate

For every question, write an independent Python calculation from the stem inputs at full precision. Compare the computed result with the stored answer before rendering. For high-risk items—trees, multi-stage cash flows, reverse solves, option boundaries, or sign-sensitive decompositions—also use a second calculation path or an inverse/reconstruction check.

The renderer's `verification.computed` field records the Python result; it is not a substitute for actually running the calculation. Do not type the intended answer into both fields and call that verification. Reject any question whose result, unit, sign, convention, or rounding cannot be reproduced exactly.

## Build and verify

Create a workbook JSON specification that follows the contract, then render it with the bundled deterministic builder:

```bash
python3 skills/generate-cfa-numerical-workbook/scripts/workbook.py render \
  --spec "/path/to/workbook.json" \
  --output "/path/to/workbook.html"

python3 skills/generate-cfa-numerical-workbook/scripts/workbook.py validate \
  --spec "/path/to/workbook.json" \
  --html "/path/to/workbook.html"
```

Open the HTML locally and inspect print preview at A4, 100% scale, with browser headers and footers disabled. Check every question page and every answer-key page for clipping, overflow, accidental blank pages, split cards/tables, missing working lines, and answer leakage. Fix the layout or mark dense items `"layout": "full"`; do not claim PDF readiness from static validation alone.

Deliver the self-contained `.html` file. Preserve the specification and Python verification artifact when the user wants an audit trail; otherwise they may remain private working files. Report the source/module, coverage count, difficulty counts, numerical-verification result, structural-validation result, and whether print preview was actually inspected.
