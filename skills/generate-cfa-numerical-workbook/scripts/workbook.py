#!/usr/bin/env python3
"""Validate a CFA numerical-workbook spec and render deterministic printable HTML."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any


DIFFICULTIES = ("Easy", "CFA-style exam level", "Very difficult")
EXPECTED_SHARES = {
    "Easy": Decimal("0.30"),
    "CFA-style exam level": Decimal("0.50"),
    "Very difficult": Decimal("0.20"),
}
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
NUMBER_RE = re.compile(r"^[+-]?(?:\d+(?:,\d{3})*|\d+)(?:\.\d+)?$")


class WorkbookError(ValueError):
    pass


def fail(message: str) -> None:
    raise WorkbookError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read valid JSON from {path}: {exc}")
    if not isinstance(data, dict):
        fail("the workbook specification must be a JSON object")
    return data


def required_text(obj: dict[str, Any], key: str, where: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        fail(f"{where}.{key} must be non-empty text")
    return value.strip()


def finite_number(value: Any, where: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{where} must be a JSON number")
    if isinstance(value, float) and not math.isfinite(value):
        fail(f"{where} must be finite")
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        fail(f"{where} is not a valid finite decimal: {exc}")


def canonical_json(spec: dict[str, Any]) -> str:
    return json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def spec_sha256(spec: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(spec).encode("utf-8")).hexdigest()


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    for key in ("title", "subtitle", "disclaimer"):
        required_text(spec, key, "workbook")

    source = spec.get("source")
    if not isinstance(source, dict):
        fail("workbook.source must be an object")
    required_text(source, "file", "workbook.source")
    required_text(source, "module", "workbook.source")

    coverage = spec.get("coverage")
    if not isinstance(coverage, list) or not coverage:
        fail("workbook.coverage must be a non-empty array")
    coverage_ids: set[str] = set()
    for index, row in enumerate(coverage, 1):
        where = f"coverage[{index}]"
        if not isinstance(row, dict):
            fail(f"{where} must be an object")
        coverage_id = required_text(row, "id", where)
        if coverage_id in coverage_ids:
            fail(f"duplicate coverage id: {coverage_id}")
        coverage_ids.add(coverage_id)
        required_text(row, "topic", where)
        required_text(row, "source_ref", where)
        if not isinstance(row.get("edge"), bool):
            fail(f"{where}.edge must be true or false")

    questions = spec.get("questions")
    if not isinstance(questions, list) or not questions:
        fail("workbook.questions must be a non-empty array")
    count = len(questions)
    if count % 10:
        fail(f"question count must be divisible by 10 for an exact 30/50/20 split; got {count}")

    difficulty_counts: Counter[str] = Counter()
    covered: Counter[str] = Counter()
    titles: set[str] = set()
    for expected_id, question in enumerate(questions, 1):
        where = f"question[{expected_id}]"
        if not isinstance(question, dict):
            fail(f"{where} must be an object")
        if question.get("id") != expected_id:
            fail(f"{where}.id must be {expected_id}")
        title = required_text(question, "title", where)
        if title.casefold() in titles:
            fail(f"duplicate question title: {title}")
        titles.add(title.casefold())
        difficulty = question.get("difficulty")
        if difficulty not in DIFFICULTIES:
            fail(f"{where}.difficulty must be one of: {', '.join(DIFFICULTIES)}")
        difficulty_counts[difficulty] += 1

        mapped = question.get("coverage_ids")
        if not isinstance(mapped, list) or not mapped:
            fail(f"{where}.coverage_ids must be a non-empty array")
        if len(mapped) != len(set(mapped)):
            fail(f"{where}.coverage_ids contains duplicates")
        for coverage_id in mapped:
            if not isinstance(coverage_id, str) or coverage_id not in coverage_ids:
                fail(f"{where} references unknown coverage id: {coverage_id!r}")
            covered[coverage_id] += 1

        required_text(question, "source_ref", where)
        stem = required_text(question, "stem", where)
        required_text(question, "rounding", where)
        if re.search(r"\b(?:select|identify which|which of the following|true or false)\b", stem, re.I):
            fail(f"{where}.stem appears non-numeric or selection-based")

        exhibit = question.get("exhibit")
        if exhibit is not None:
            if not isinstance(exhibit, dict):
                fail(f"{where}.exhibit must be null or an object")
            headers = exhibit.get("headers")
            rows = exhibit.get("rows")
            if not isinstance(headers, list) or not headers or not all(isinstance(x, str) and x.strip() for x in headers):
                fail(f"{where}.exhibit.headers must be a non-empty text array")
            if not isinstance(rows, list) or not rows:
                fail(f"{where}.exhibit.rows must be a non-empty array")
            for row_index, row in enumerate(rows, 1):
                if not isinstance(row, list) or len(row) != len(headers):
                    fail(f"{where}.exhibit row {row_index} must match the header width")
                if not all(isinstance(cell, (str, int, float)) and not isinstance(cell, bool) for cell in row):
                    fail(f"{where}.exhibit row {row_index} contains an invalid cell")

        answer = question.get("answer")
        if not isinstance(answer, dict):
            fail(f"{where}.answer must be an object")
        answer_value = finite_number(answer.get("value"), f"{where}.answer.value")
        decimals = answer.get("decimals")
        if isinstance(decimals, bool) or not isinstance(decimals, int) or not 0 <= decimals <= 8:
            fail(f"{where}.answer.decimals must be an integer from 0 through 8")
        unit = answer.get("unit")
        if not isinstance(unit, str) or len(unit) > 32 or any(character in unit for character in "<>\n\r"):
            fail(f"{where}.answer.unit must be a short plain-text suffix")
        if re.search(r"\d", unit) and not re.fullmatch(r"per \d+(?:,\d{3})* par", unit.strip(), re.I):
            fail(f"{where}.answer.unit may contain digits only in a conventional 'per N par' basis")

        verification = question.get("verification")
        if not isinstance(verification, dict):
            fail(f"{where}.verification must be an object")
        computed = finite_number(verification.get("computed"), f"{where}.verification.computed")
        required_text(verification, "method", f"{where}.verification")
        quantum = Decimal(1).scaleb(-decimals)
        if answer_value.quantize(quantum, rounding=ROUND_HALF_UP) != computed.quantize(quantum, rounding=ROUND_HALF_UP):
            fail(
                f"{where} answer mismatch at {decimals} decimals: "
                f"stored {answer_value}, computed {computed}"
            )

        layout = question.get("layout")
        if layout not in ("half", "full"):
            fail(f"{where}.layout must be 'half' or 'full'")
        default_lines = 10 if layout == "half" else 24
        working_lines = question.get("working_lines", default_lines)
        if isinstance(working_lines, bool) or not isinstance(working_lines, int) or not 4 <= working_lines <= 30:
            fail(f"{where}.working_lines must be an integer from 4 through 30")

    expected_counts = {difficulty: int(EXPECTED_SHARES[difficulty] * count) for difficulty in DIFFICULTIES}
    if difficulty_counts != Counter(expected_counts):
        fail(f"difficulty counts must be {expected_counts}; got {dict(difficulty_counts)}")

    missing_coverage = sorted(coverage_ids - set(covered))
    if missing_coverage:
        fail(f"uncovered module-map rows: {', '.join(missing_coverage)}")

    return {
        "question_count": count,
        "difficulty_counts": expected_counts,
        "coverage_count": len(coverage_ids),
        "edge_count": sum(1 for row in coverage if row["edge"]),
    }


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def format_answer(answer: dict[str, Any]) -> str:
    value = Decimal(str(answer["value"]))
    decimals = answer["decimals"]
    quantum = Decimal(1).scaleb(-decimals)
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    numeric = f"{rounded:,.{decimals}f}"
    unit = answer["unit"].strip()
    return numeric if not unit else f"{numeric} {unit}"


def render_exhibit(exhibit: dict[str, Any] | None) -> str:
    if exhibit is None:
        return ""
    headers = "".join(f'<th scope="col">{esc(cell)}</th>' for cell in exhibit["headers"])
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>"
        for row in exhibit["rows"]
    )
    return f'<table class="exhibit"><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>'


def render_question(question: dict[str, Any]) -> str:
    layout = question["layout"]
    default_lines = 10 if layout == "half" else 24
    working_lines = question.get("working_lines", default_lines)
    writing_rules = "".join('<span class="writing-rule" aria-hidden="true"></span>' for _ in range(working_lines))
    exhibit_html = render_exhibit(question.get("exhibit"))
    exhibit_block = f"  {exhibit_html}\n" if exhibit_html else ""
    return f'''<article class="question {layout}" data-question-id="{question['id']}" data-difficulty="{esc(question['difficulty'])}">
  <h2>Question {question['id']} - {esc(question['title'])}</h2>
  <div class="difficulty">Difficulty: {esc(question['difficulty'])}</div>
  <p class="stem">{esc(question['stem'])}</p>
{exhibit_block}  <p class="rounding">{esc(question['rounding'])}</p>
  <div class="answer-line"><span>Final numeric answer:</span><span class="answer-rule" aria-hidden="true"></span></div>
  <div class="working-label">Working / solution space</div>
  <div class="working-space">{writing_rules}</div>
</article>'''


def paginate_questions(questions: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    pages: list[list[dict[str, Any]]] = []
    pending_half: list[dict[str, Any]] = []
    for question in questions:
        if question["layout"] == "full":
            if pending_half:
                pages.append(pending_half)
                pending_half = []
            pages.append([question])
        else:
            pending_half.append(question)
            if len(pending_half) == 2:
                pages.append(pending_half)
                pending_half = []
    if pending_half:
        pages.append(pending_half)
    return pages


def render_question_pages(spec: dict[str, Any]) -> str:
    pages = paginate_questions(spec["questions"])
    blocks = []
    for page_no, page_questions in enumerate(pages, 1):
        question_html = "\n".join(render_question(question) for question in page_questions)
        blocks.append(f'''<section class="sheet question-sheet" aria-label="Question page {page_no} of {len(pages)}">
  <header class="page-header">
    <div class="header-row"><h1>{esc(spec['title'])}</h1><span class="page-progress">Question pages: {page_no}/{len(pages)}</span></div>
    <div class="subtitle">{esc(spec['subtitle'])}</div>
  </header>
  <main class="questions">{question_html}</main>
  <footer class="page-footer"><span>{esc(spec['disclaimer'])}</span><span>{page_no}</span></footer>
</section>''')
    return "\n".join(blocks)


def render_answer_key_pages(spec: dict[str, Any], rows_per_page: int = 24) -> str:
    questions = spec["questions"]
    chunks = [questions[index:index + rows_per_page] for index in range(0, len(questions), rows_per_page)]
    blocks = []
    for page_index, chunk in enumerate(chunks, 1):
        rows = "".join(
            f'<tr data-answer-id="{q["id"]}"><td>{q["id"]}</td><td>{esc(q["difficulty"])}</td>'
            f'<td>{esc(q["title"])}</td><td>{esc(format_answer(q["answer"]))}</td></tr>'
            for q in chunk
        )
        blocks.append(f'''<section class="sheet answer-sheet" aria-label="Answer key page {page_index} of {len(chunks)}">
  <header><h1>Answer Key</h1><p class="answer-intro">Final numeric answers only. Remove or cover these pages before attempting the workbook.</p></header>
  <main>
    <table class="answer-table">
      <thead><tr><th class="q-col" scope="col">Q</th><th class="difficulty-col" scope="col">Difficulty</th><th scope="col">Topic</th><th class="answer-col" scope="col">Final answer</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </main>
  <footer class="page-footer"><span>{esc(spec['disclaimer'])}</span><span>Answer key {page_index}/{len(chunks)}</span></footer>
</section>''')
    return "\n".join(blocks)


def public_manifest(spec: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "spec_sha256": spec_sha256(spec),
        **summary,
        "coverage": [
            {"id": row["id"], "topic": row["topic"], "edge": row["edge"]}
            for row in spec["coverage"]
        ],
        "questions": [
            {
                "id": q["id"],
                "difficulty": q["difficulty"],
                "coverage_ids": q["coverage_ids"],
                "answer": format_answer(q["answer"]),
            }
            for q in spec["questions"]
        ],
    }


def render(spec: dict[str, Any], template_path: Path) -> str:
    summary = validate_spec(spec)
    try:
        template = template_path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read HTML template {template_path}: {exc}")
    manifest = json.dumps(public_manifest(spec, summary), ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")
    replacements = {
        "{{SPEC_SHA256}}": spec_sha256(spec),
        "{{DOCUMENT_TITLE}}": esc(spec["title"]),
        "{{QUESTION_PAGES}}": render_question_pages(spec),
        "{{ANSWER_KEY_PAGES}}": render_answer_key_pages(spec),
        "{{MANIFEST_JSON}}": manifest,
    }
    output = template
    for marker, value in replacements.items():
        output = output.replace(marker, value)
    leftovers = PLACEHOLDER_RE.findall(output)
    if leftovers:
        fail(f"unresolved template placeholders: {', '.join(sorted(set(leftovers)))}")
    return output


def extract_manifest(document: str) -> dict[str, Any]:
    match = re.search(
        r'<script id="workbook-manifest" type="application/json">(.*?)</script>',
        document,
        flags=re.DOTALL,
    )
    if not match:
        fail("rendered HTML has no workbook manifest")
    try:
        manifest = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        fail(f"rendered HTML workbook manifest is invalid: {exc}")
    if not isinstance(manifest, dict):
        fail("rendered HTML workbook manifest must be an object")
    return manifest


def validate_html(spec: dict[str, Any], document: str) -> dict[str, Any]:
    summary = validate_spec(spec)
    if PLACEHOLDER_RE.search(document):
        fail("rendered HTML contains an unresolved template placeholder")
    manifest = extract_manifest(document)
    expected_hash = spec_sha256(spec)
    if manifest != public_manifest(spec, summary):
        fail("rendered HTML manifest does not match the supplied specification")
    if f'content="{expected_hash}"' not in document:
        fail("rendered HTML meta hash does not match the supplied specification")
    if "@page { size: A4 portrait; margin: 0; }" not in document:
        fail("rendered HTML is missing the A4 print rule")
    if re.search(r'<(?:script|img|link)[^>]+(?:src|href)=["\'](?:https?:)?//', document, re.I):
        fail("rendered HTML contains a remote dependency")
    question_ids = [int(value) for value in re.findall(r'data-question-id="(\d+)"', document)]
    answer_ids = [int(value) for value in re.findall(r'data-answer-id="(\d+)"', document)]
    expected_ids = list(range(1, len(spec["questions"]) + 1))
    if question_ids != expected_ids:
        fail(f"rendered question IDs do not match the specification: {question_ids}")
    if answer_ids != expected_ids:
        fail(f"rendered answer-key IDs do not match the specification: {answer_ids}")
    for question in spec["questions"]:
        rendered_answer = format_answer(question["answer"])
        numeric_part = rendered_answer.split(" ", 1)[0]
        if not NUMBER_RE.fullmatch(numeric_part):
            fail(f"question {question['id']} does not render as one numeric scalar: {rendered_answer}")
        if esc(rendered_answer) not in document:
            fail(f"question {question['id']} final answer is missing from the answer key")
    return summary


def default_template_path() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "workbook-template.html"


def command_render(args: argparse.Namespace) -> None:
    spec = read_json(args.spec)
    document = render(spec, args.template)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(document, encoding="utf-8")
    summary = validate_html(spec, document)
    print(f"Rendered {args.output}")
    print(json.dumps(summary, sort_keys=True))


def command_validate(args: argparse.Namespace) -> None:
    spec = read_json(args.spec)
    try:
        document = args.html.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read HTML from {args.html}: {exc}")
    summary = validate_html(spec, document)
    print(f"Validated {args.html}")
    print(json.dumps(summary, sort_keys=True))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    render_parser = subparsers.add_parser("render", help="validate a spec and render HTML")
    render_parser.add_argument("--spec", required=True, type=Path)
    render_parser.add_argument("--output", required=True, type=Path)
    render_parser.add_argument("--template", type=Path, default=default_template_path())
    render_parser.set_defaults(func=command_render)

    validate_parser = subparsers.add_parser("validate", help="validate a spec and its rendered HTML")
    validate_parser.add_argument("--spec", required=True, type=Path)
    validate_parser.add_argument("--html", required=True, type=Path)
    validate_parser.set_defaults(func=command_validate)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        args.func(args)
    except WorkbookError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
