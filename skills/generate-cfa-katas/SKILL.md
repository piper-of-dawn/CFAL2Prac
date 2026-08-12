---
name: generate-cfa-katas
description: Generate a requested number of source-locked CFA Level II Katas, defaulting to 21, from the repository's PDF curriculum files. Use when creating, extending, validating, or repairing very easy, first-principles CFA practice questions stored under the matching mcq/quiz/data subject directory.
---

# Generate CFA Katas

Create high-repetition practice questions that make one curriculum primitive stick. The requested count means **new** Katas; use `21` when no count is given. The output is a JSON file under `mcq/quiz/data/<Subject>/`. Create the subject folder when it does not exist.

## Non-negotiable authority

Treat only this checkout's `PDF/` folder as content authority. Do not use prior knowledge, another CFA level, Schweser material, web sources, or a plausible but unverified inference. Read the relevant official curriculum PDF and extract only the exact module/subsection needed. If the topic, rule, condition, formula, or distractor cannot be traced to the source, omit it and report the grounding gap instead of filling it in.

Prefer `PDF/CFAOfficial/`; do not use `PDF/Schweser/` as a source. Never say “PDF” in a public question or explanation.

## Output and schema

Read `references/level1-json-contract.md` before drafting. Match the Level I kata schema exactly:

```json
{
  "id": 1,
  "model": "ChatGPT",
  "topic": "Curriculum-based primitive",
  "stem": "Self-contained question?",
  "options": {"A": "...", "B": "...", "C": "..."},
  "correct_answer": "A",
  "explanation": "<h3>...</h3><p>...</p><p>...</p><p>...</p>"
}
```

Use a new file named `<Topic> (Katas).json` unless the user explicitly names an existing file. For an existing file, parse and validate it, preserve all prior objects, and append the requested number with sequential IDs from the current highest ID plus one. Do not rewrite or delete existing questions. A new file starts at `1`.

## Question standard

- Test exactly one primitive per Kata. Repeat a concept through distinct applications or close boundary cases, never by paraphrasing the same question.
- Make every Kata objectively answerable, self-contained, and intentionally easy.
- Use numerical Katas whenever the sourced primitive is numerical. Include every input in the stem and use only arithmetic a student can comfortably do in their head: small integers, friendly decimals, simple percentages, or clean fractions. Do not hide a needed input in an exhibit or footnote.
- Use a small number of deliberate attention checks only when the easily ignored statement is explicit, material, and source-supported. It must not make the question ambiguous or require a trick outside the curriculum.
- Use exactly three distinct, plausible options. Build each wrong option from a specific source-supported near miss: an intermediate result, one omitted step, reversed relation, wrong sign/direction, wrong condition, or closely neighbouring definition. Never use filler or absurd distractors.
- Balance correct letters across the complete newly generated batch as closely as possible; for 21, use seven each of A, B, and C. Do not let answer position reveal a pattern.
- Keep the language direct, simple, memorable, and conversational. Teach as if speaking to one student, using a brief metaphor only when it clarifies the sourced mechanism. Do not use jargon not present in the curriculum.

## Explanation standard

Use exactly four HTML blocks as specified in the contract. Start from the primitive, state the governing source-backed rule, apply it to the facts, and then explain each distractor as a precise tempting error. Be vivid and casual, but never introduce an analogy, fact, or causal claim that extends beyond the curriculum. A long explanation is welcome when it genuinely makes the mechanism memorable.

## Required workflow

1. Locate the official source and the requested module/topic. Extract text with page markers if no reliable extraction already exists. Stop if the source boundaries are unclear.
2. Locate the destination subject folder and any target JSON file. Read existing objects before generating anything.
3. Build a private source ledger for each Kata: source page, exact supporting text, primitive, correct derivation, and the specific error behind each distractor. Do not publish this ledger in the JSON.
4. Draft one Kata at a time. For every numerical question, independently compute the answer using the values in its stem; reject it if the arithmetic is not mental-math friendly.
5. Audit every stem condition, number, option, and explanation sentence against its ledger. Reject unsupported material, duplicated primitives, multi-step bundles, and generic distractors.
6. Write only the valid JSON array to the topic file.
7. Run the bundled validator, then run `jq empty` on the written JSON. The validator checks structure; it cannot establish semantic source grounding, so complete the source-ledger audit before reporting success.

```bash
python3 skills/generate-cfa-katas/scripts/validate_katas.py \
  --file "mcq/quiz/data/<Subject>/<Topic> (Katas).json" \
  --new-count <requested-count>
```

Report the source used, destination file, number appended or created, and the validation result. If the source fidelity audit fails, report the failed item and do not write it.
