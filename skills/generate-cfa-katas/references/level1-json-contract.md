# Level I Kata JSON contract

The reference files are `/home/karma/CFAPractice/mcq/quiz/data/**/*.json`. Kata files consistently use these public fields:

```json
{
  "id": 1,
  "model": "ChatGPT",
  "topic": "One curriculum primitive",
  "stem": "A self-contained question ending in ? or :",
  "options": {
    "A": "First distinct option",
    "B": "Second distinct option",
    "C": "Third distinct option"
  },
  "correct_answer": "A",
  "explanation": "<h3>First Principles Thinking: core idea</h3><p><strong>A is correct.</strong> Source-grounded rule, mechanism, and application.</p><p>Why the other options are wrong</p><p><strong>B:</strong> Specific source-grounded error. <strong>C:</strong> Specific source-grounded error.</p>"
}
```

`type` appears in some historical files but is not required. Do not add fields that are not in this contract. `id` is an integer, `model` is a non-empty string, and the three option keys are exactly `A`, `B`, and `C`.

The explanation must contain exactly four top-level HTML blocks in this order:

1. `<h3>First Principles Thinking: ...</h3>`
2. `<p><strong>X is correct.</strong> ...</p>`
3. `<p>Why the other options are wrong</p>`
4. `<p><strong>Y:</strong> ... <strong>Z:</strong> ...</p>`

Only `h3`, `p`, and `strong` tags are allowed. `X` is the correct answer; `Y` and `Z` are the other answer letters.
