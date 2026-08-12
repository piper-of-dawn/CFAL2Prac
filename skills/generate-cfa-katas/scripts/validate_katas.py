#!/usr/bin/env python3
"""Validate the local Level I-compatible CFA Kata JSON contract."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


ALLOWED_KEYS = {
    "id", "model", "type", "topic", "stem", "options", "correct_answer", "explanation"
}
REQUIRED_KEYS = {"id", "model", "topic", "stem", "options", "correct_answer", "explanation"}


class ExplanationParser(HTMLParser):
    allowed = {"h3", "p", "strong"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.top_tags: list[str] = []
        self.top_text: list[str] = []
        self.strong_text: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in self.allowed or attrs:
            self.errors.append(f"disallowed HTML: <{tag}>")
        if not self.stack:
            self.top_tags.append(tag)
            self.top_text.append("")
        self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unbalanced HTML near </{tag}>")
            return
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        if not self.stack:
            if data.strip():
                self.errors.append("text outside HTML blocks")
            return
        self.top_text[-1] += data
        if self.stack[-1] == "strong":
            self.strong_text.append(data)

    def valid(self, answer: str) -> bool:
        if self.stack:
            self.errors.append("unclosed HTML")
        if self.top_tags != ["h3", "p", "p", "p"]:
            self.errors.append("must contain exactly h3, p, p, p top-level blocks")
        elif not self.top_text[0].strip().startswith("First Principles Thinking:"):
            self.errors.append("heading must begin 'First Principles Thinking:'")
        elif self.top_text[2].strip() != "Why the other options are wrong":
            self.errors.append("third block must be 'Why the other options are wrong'")
        expected_wrong = {"A", "B", "C"} - {answer}
        strong = [value.strip() for value in self.strong_text]
        if len(strong) != 3:
            self.errors.append("must contain one correct and two distractor strong labels")
        elif strong[0] != f"{answer} is correct." or {value.rstrip(":") for value in strong[1:]} != expected_wrong:
            self.errors.append("strong labels must name the correct answer and both distractors")
        return not self.errors


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def validate_item(item: object, position: int, errors: list[str]) -> str | None:
    prefix = f"item {position}"
    if not isinstance(item, dict):
        fail(errors, f"{prefix}: must be an object")
        return None
    unknown = set(item) - ALLOWED_KEYS
    missing = REQUIRED_KEYS - set(item)
    if unknown:
        fail(errors, f"{prefix}: unsupported keys: {', '.join(sorted(unknown))}")
    if missing:
        fail(errors, f"{prefix}: missing keys: {', '.join(sorted(missing))}")
        return None
    if not isinstance(item["id"], int) or isinstance(item["id"], bool):
        fail(errors, f"{prefix}: id must be an integer")
    for key in ("model", "topic", "stem", "explanation"):
        if not isinstance(item[key], str) or not item[key].strip():
            fail(errors, f"{prefix}: {key} must be a non-empty string")
    if isinstance(item["stem"], str) and not item["stem"].rstrip().endswith(("?", ":")):
        fail(errors, f"{prefix}: stem must end with ? or :")
    options = item["options"]
    if not isinstance(options, dict) or list(options) != ["A", "B", "C"]:
        fail(errors, f"{prefix}: options must be an A/B/C object in that order")
    elif any(not isinstance(value, str) or not value.strip() for value in options.values()):
        fail(errors, f"{prefix}: every option must be a non-empty string")
    elif len(set(options.values())) != 3:
        fail(errors, f"{prefix}: options must be distinct")
    answer = item["correct_answer"]
    if answer not in {"A", "B", "C"}:
        fail(errors, f"{prefix}: correct_answer must be A, B, or C")
    explanation = item["explanation"]
    if isinstance(explanation, str) and answer in {"A", "B", "C"}:
        parser = ExplanationParser()
        parser.feed(explanation)
        parser.close()
        if not parser.valid(answer):
            for message in parser.errors:
                fail(errors, f"{prefix}: explanation {message}")
    return answer if answer in {"A", "B", "C"} else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--new-count", type=int, help="number of newly added Katas")
    args = parser.parse_args()
    errors: list[str] = []
    try:
        data = json.loads(args.file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    if not isinstance(data, list) or not data:
        print("INVALID: top level must be a non-empty JSON array", file=sys.stderr)
        return 1
    answers = [validate_item(item, index, errors) for index, item in enumerate(data, 1)]
    ids = [item.get("id") for item in data if isinstance(item, dict)]
    if ids != list(range(1, len(data) + 1)):
        fail(errors, "ids must be sequential integers from 1 through the array length")
    if args.new_count is not None:
        if args.new_count < 1:
            fail(errors, "new-count must be positive")
        elif len(data) < args.new_count:
            fail(errors, "file contains fewer objects than new-count")
        else:
            recent = answers[-args.new_count:]
            counts = Counter(answer for answer in recent if answer)
            if max(counts.values(), default=0) - min(counts.values(), default=0) > 1:
                fail(errors, "new batch correct-answer letters are not balanced within one")
    if errors:
        print("INVALID:", *[f"- {error}" for error in errors], sep="\n", file=sys.stderr)
        return 1
    print(f"VALID: {args.file} ({len(data)} Katas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
