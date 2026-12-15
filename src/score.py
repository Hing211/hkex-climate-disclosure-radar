#!/usr/bin/env python3
"""Score and summarise HKEX climate-disclosure rubric assessments.

This module deliberately uses only the Python standard library so that the
project is easy to run and audit. It reads a rubric CSV and a scores CSV,
validates both, and generates a Markdown summary.

Usage:
    python3 src/score.py \
        --scores data/scores.csv \
        --rubric rubric.csv \
        --output outputs/summary.md
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PILLARS: Tuple[str, ...] = (
    "governance",
    "strategy",
    "risk_management",
    "metrics_targets",
)

PILLAR_LABELS: Dict[str, str] = {
    "governance": "Governance",
    "strategy": "Strategy",
    "risk_management": "Risk management",
    "metrics_targets": "Metrics & targets",
}

SCORE_MIN = 0
SCORE_MAX = 3

RUBRIC_COLUMNS: Tuple[str, ...] = (
    "criterion_id",
    "pillar",
    "criterion_name",
    "question",
    "hkex_ref",
    "required_elements",
    "score_0",
    "score_1",
    "score_2",
    "score_3",
    "common_gaps",
    "evidence_to_capture",
)

SCORE_COLUMNS: Tuple[str, ...] = (
    "company",
    "stock_code",
    "sector",
    "fiscal_year",
    "report_url",
    "pillar",
    "criterion_id",
    "score",
    "evidence",
    "source_ref",
    "reviewer",
    "review_date",
    "notes",
)

REQUIRED_SCORE_FIELDS: Tuple[str, ...] = (
    "company",
    "stock_code",
    "sector",
    "fiscal_year",
    "report_url",
    "pillar",
    "criterion_id",
    "score",
    "source_ref",
    "reviewer",
)

SCORE_DISCLAIMER = (
    "These scores measure the completeness and specificity of disclosure against "
    "the project rubric. They are not a legal compliance determination, not an "
    "assessment of a company's climate performance, and not investment advice. "
    "Scores are researcher judgements and should be read with the evidence and "
    "limitations in the accompanying methodology."
)


class DataError(Exception):
    """Raised when input files are missing or structurally invalid."""


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def _read_csv(path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    """Read a CSV as dictionaries, returning fieldnames and rows.

    Raises DataError for missing files or a missing header row.
    """
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise DataError(f"{path}: no header row found")
            fieldnames = [name.strip() for name in reader.fieldnames]
            rows: List[Dict[str, str]] = []
            for raw in reader:
                if raw is None:
                    continue
                if all((value or "").strip() == "" for value in raw.values()):
                    continue
                rows.append({(key or "").strip(): (value or "").strip() for key, value in raw.items()})
            return fieldnames, rows
    except FileNotFoundError as exc:
        raise DataError(f"{path}: file not found") from exc
    except UnicodeDecodeError as exc:
        raise DataError(f"{path}: could not decode as UTF-8") from exc
    except csv.Error as exc:
        raise DataError(f"{path}: CSV error: {exc}") from exc


def load_rubric(path: Path) -> Dict[str, Dict[str, str]]:
    """Load and validate the rubric CSV.

    Returns a mapping of criterion_id -> rubric row. Raises DataError if the
    file is structurally invalid.
    """
    fieldnames, rows = _read_csv(path)
    missing = [column for column in RUBRIC_COLUMNS if column not in fieldnames]
    if missing:
        raise DataError(f"{path}: missing rubric columns: {', '.join(missing)}")

    rubric: Dict[str, Dict[str, str]] = {}
    errors: List[str] = []
    for row_number, row in enumerate(rows, start=2):
        criterion_id = row.get("criterion_id", "")
        if not criterion_id:
            errors.append(f"{path}: row {row_number}: criterion_id is empty")
            continue
        if criterion_id in rubric:
            errors.append(f"{path}: row {row_number}: duplicate criterion_id {criterion_id!r}")
            continue
        pillar = row.get("pillar", "")
        if pillar not in PILLARS:
            errors.append(f"{path}: row {row_number}: invalid pillar {pillar!r}")
            continue
        rubric[criterion_id] = row

    if not rubric:
        errors.append(f"{path}: rubric has no criteria")
    if errors:
        raise DataError("\n".join(errors))
    return rubric


def load_scores(path: Path) -> List[Dict[str, str]]:
    """Load a scores CSV as raw strings. Structural validation happens later."""
    fieldnames, rows = _read_csv(path)
    missing = [column for column in SCORE_COLUMNS if column not in fieldnames]
    if missing:
        raise DataError(f"{path}: missing score columns: {', '.join(missing)}")
    return rows


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _is_iso_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def validate_scores(
    rows: Iterable[Dict[str, str]],
    rubric: Dict[str, Dict[str, str]],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Validate raw score rows.

    Returns (normalised_rows, errors). Normalised rows have an integer score.
    """
    normalised: List[Dict[str, Any]] = []
    errors: List[str] = []
    seen: Dict[Tuple[str, str, str, str], int] = {}

    for row_number, raw in enumerate(rows, start=2):
        row = {key: (value or "").strip() for key, value in raw.items()}
        prefix = f"scores row {row_number}"

        missing_fields = [field for field in REQUIRED_SCORE_FIELDS if not row.get(field)]
        if missing_fields:
            errors.append(f"{prefix}: missing required field(s): {', '.join(missing_fields)}")

        criterion_id = row.get("criterion_id", "")
        if criterion_id and criterion_id not in rubric:
            errors.append(f"{prefix}: unknown criterion_id {criterion_id!r}")

        pillar = row.get("pillar", "")
        if pillar and pillar not in PILLARS:
            errors.append(f"{prefix}: invalid pillar {pillar!r}")
        if criterion_id in rubric and pillar and pillar != rubric[criterion_id]["pillar"]:
            errors.append(
                f"{prefix}: criterion {criterion_id!r} belongs to pillar "
                f"{rubric[criterion_id]['pillar']!r}, not {pillar!r}"
            )

        score_value: Any = row.get("score", "")
        try:
            score = int(score_value)
        except (TypeError, ValueError):
            errors.append(f"{prefix}: score must be an integer from {SCORE_MIN} to {SCORE_MAX}, got {score_value!r}")
            score = None
        else:
            if not SCORE_MIN <= score <= SCORE_MAX:
                errors.append(f"{prefix}: score {score} is outside {SCORE_MIN}-{SCORE_MAX}")
                score = None

        if score is not None and score > 0 and not row.get("evidence"):
            errors.append(f"{prefix}: evidence is required when score > 0")

        review_date = row.get("review_date", "")
        if review_date and not _is_iso_date(review_date):
            errors.append(f"{prefix}: review_date must be ISO format (YYYY-MM-DD), got {review_date!r}")

        if not row.get("source_ref"):
            errors.append(f"{prefix}: source_ref is required")

        key = (
            row.get("company", "").lower(),
            row.get("fiscal_year", ""),
            criterion_id,
            row.get("reviewer", "").lower(),
        )
        if all(key[0:1]) and criterion_id and row.get("reviewer"):
            if key in seen:
                errors.append(
                    f"{prefix}: duplicate score for {row.get('company')} / {row.get('fiscal_year')} / "
                    f"{criterion_id} by reviewer {row.get('reviewer')} (first seen at row {seen[key]})"
                )
            else:
                seen[key] = row_number

        # Continue through all rows so the user sees every problem at once.
        normalised.append(
            {
                "company": row.get("company", ""),
                "stock_code": row.get("stock_code", ""),
                "sector": row.get("sector", ""),
                "fiscal_year": row.get("fiscal_year", ""),
                "report_url": row.get("report_url", ""),
                "pillar": pillar,
                "criterion_id": criterion_id,
                "score": score,
                "evidence": row.get("evidence", ""),
                "source_ref": row.get("source_ref", ""),
                "reviewer": row.get("reviewer", ""),
                "review_date": review_date,
                "notes": row.get("notes", ""),
            }
        )

    return normalised, errors


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def aggregate(
    rows: Sequence[Dict[str, Any]],
    rubric: Dict[str, Dict[str, str]],
) -> List[Dict[str, Any]]:
    """Aggregate normalised score rows to one record per company/fiscal year.

    If more than one reviewer scored the same criterion, the mean of those
    scores is used for the company-level summary. Inter-rater agreement is
    reported separately.
    """
    groups: Dict[Tuple[str, str, str, str, str], List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("score") is None:
            continue
        key = (
            row["company"],
            row["stock_code"],
            row["sector"],
            row["fiscal_year"],
            row["report_url"],
        )
        groups[key].append(row)

    rubric_criteria = len(rubric)
    aggregates: List[Dict[str, Any]] = []

    for (company, stock_code, sector, fiscal_year, report_url), group_rows in groups.items():
        by_criterion: Dict[str, List[float]] = defaultdict(list)
        reviewers = set()
        for row in group_rows:
            by_criterion[row["criterion_id"]].append(float(row["score"]))
            reviewers.add(row["reviewer"])

        criterion_means = {cid: _mean(scores) for cid, scores in by_criterion.items()}
        criteria_scored = len(criterion_means)
        max_for_scored = criteria_scored * SCORE_MAX
        full_max = rubric_criteria * SCORE_MAX
        total_score = sum(criterion_means.values())
        score_pct = (total_score / max_for_scored * 100.0) if max_for_scored else 0.0
        full_pct = (total_score / full_max * 100.0) if full_max else 0.0

        pillar_scores: Dict[str, Dict[str, Any]] = {}
        for pillar in PILLARS:
            criterion_ids = [cid for cid, meta in rubric.items() if meta["pillar"] == pillar]
            pillar_total = sum(criterion_means.get(cid, 0.0) for cid in criterion_ids)
            pillar_max = len(criterion_ids) * SCORE_MAX
            pillar_scores[pillar] = {
                "score": pillar_total,
                "max": pillar_max,
                "pct": (pillar_total / pillar_max * 100.0) if pillar_max else 0.0,
                "criteria_scored": sum(1 for cid in criterion_ids if cid in criterion_means),
                "criteria_total": len(criterion_ids),
            }

        aggregates.append(
            {
                "company": company,
                "stock_code": stock_code,
                "sector": sector,
                "fiscal_year": fiscal_year,
                "report_url": report_url,
                "reviewers": sorted(reviewers),
                "criteria_scored": criteria_scored,
                "criteria_total": rubric_criteria,
                "complete": criteria_scored == rubric_criteria,
                "total_score": total_score,
                "max_for_scored": max_for_scored,
                "full_max": full_max,
                "score_pct": score_pct,
                "full_pct": full_pct,
                "pillars": pillar_scores,
                "rows": len(group_rows),
            }
        )

    aggregates.sort(
        key=lambda item: (
            0 if item["complete"] else 1,
            -item["full_pct"] if item["complete"] else -item["score_pct"],
            item["company"].lower(),
        )
    )
    return aggregates


def inter_rater_agreement(rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Compute simple exact and within-one agreement for reviewer pairs.

    Only criteria scored by both reviewers in a pair are compared. This is a
    simple agreement statistic, not a chance-corrected reliability coefficient.
    """
    scored: Dict[Tuple[str, str, str], Dict[str, int]] = defaultdict(dict)
    for row in rows:
        if row.get("score") is None:
            continue
        key = (row["company"], row["fiscal_year"], row["criterion_id"])
        scored[key][row["reviewer"]] = int(row["score"])

    pair_data: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for reviewers in scored.values():
        if len(reviewers) < 2:
            continue
        reviewer_names = sorted(reviewers)
        for i, first in enumerate(reviewer_names):
            for second in reviewer_names[i + 1 :]:
                pair = (first, second)
                entry = pair_data.setdefault(
                    pair,
                    {
                        "first": first,
                        "second": second,
                        "n": 0,
                        "exact": 0,
                        "within_one": 0,
                        "abs_diff_sum": 0,
                    },
                )
                diff = abs(reviewers[first] - reviewers[second])
                entry["n"] += 1
                entry["exact"] += int(diff == 0)
                entry["within_one"] += int(diff <= 1)
                entry["abs_diff_sum"] += diff

    results: List[Dict[str, Any]] = []
    for entry in pair_data.values():
        n = entry["n"]
        results.append(
            {
                "first": entry["first"],
                "second": entry["second"],
                "n": n,
                "exact_pct": (entry["exact"] / n * 100.0) if n else 0.0,
                "within_one_pct": (entry["within_one"] / n * 100.0) if n else 0.0,
                "mean_abs_diff": (entry["abs_diff_sum"] / n) if n else 0.0,
            }
        )
    results.sort(key=lambda item: (item["first"].lower(), item["second"].lower()))
    return results


# ---------------------------------------------------------------------------
# Markdown rendering
# ---------------------------------------------------------------------------


def _fmt(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}"


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def build_markdown(
    rows: Sequence[Dict[str, Any]],
    rubric: Dict[str, Dict[str, str]],
    *,
    scores_path: str = "data/scores.csv",
    generated_at: str | None = None,
) -> str:
    """Build the Markdown summary from normalised rows and rubric."""
    if generated_at is None:
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    aggregates = aggregate(rows, rubric)
    agreement = inter_rater_agreement(rows)

    lines: List[str] = [
        "# HKEX Climate Disclosure Radar — Scoring Summary",
        "",
        f"Generated: {generated_at}",
        "",
        f"Source rows: `{scores_path}`  ",
        f"Rubric criteria: {len(rubric)}  ",
        f"Scored company-years: {len(aggregates)}  ",
        f"Score rows (including multiple reviewers): {len(rows)}",
        "",
        "> " + SCORE_DISCLAIMER,
        "",
    ]

    if not aggregates:
        lines += [
            "## No scores yet",
            "",
            "Add rows to `data/scores.csv` using the template in `data/README.md`, then run "
            "`python3 src/score.py` again.",
            "",
        ]
        return "\n".join(lines)

    complete = [item for item in aggregates if item["complete"]]
    partial = [item for item in aggregates if not item["complete"]]

    lines += ["## 1. Fully scored companies", ""]
    if complete:
        headers = [
            "Company",
            "Code",
            "Sector",
            "FY",
            "Reviewer(s)",
            "Total (mean)",
            "Score %",
            "Governance %",
            "Strategy %",
            "Risk %",
            "Metrics %",
        ]
        table_rows = []
        for item in complete:
            table_rows.append(
                [
                    item["company"],
                    item["stock_code"],
                    item["sector"],
                    item["fiscal_year"],
                    ", ".join(item["reviewers"]),
                    f"{_fmt(item['total_score'])} / {item['full_max']}",
                    _fmt(item["full_pct"]),
                    _fmt(item["pillars"]["governance"]["pct"]),
                    _fmt(item["pillars"]["strategy"]["pct"]),
                    _fmt(item["pillars"]["risk_management"]["pct"]),
                    _fmt(item["pillars"]["metrics_targets"]["pct"]),
                ]
            )
        lines += _table(headers, table_rows)
    else:
        lines += ["_No company has been scored on all rubric criteria yet._"]
    lines += [""]

    lines += ["## 2. Partially scored companies", ""]
    if partial:
        headers = [
            "Company",
            "Code",
            "Sector",
            "FY",
            "Criteria scored",
            "Score % (of scored)",
            "Full-rubric %",
        ]
        table_rows = []
        for item in partial:
            table_rows.append(
                [
                    item["company"],
                    item["stock_code"],
                    item["sector"],
                    item["fiscal_year"],
                    f"{item['criteria_scored']} / {item['criteria_total']}",
                    _fmt(item["score_pct"]),
                    _fmt(item["full_pct"]),
                ]
            )
        lines += _table(headers, table_rows)
    else:
        lines += ["_No partial scores._"]
    lines += [""]

    lines += ["## 3. Pillar averages (fully scored companies only)", ""]
    if complete:
        headers = ["Pillar", "Average score %", "Companies included"]
        table_rows = []
        for pillar in PILLARS:
            values = [item["pillars"][pillar]["pct"] for item in complete]
            table_rows.append(
                [
                    PILLAR_LABELS[pillar],
                    _fmt(_mean(values)),
                    str(len(values)),
                ]
            )
        lines += _table(headers, table_rows)
    else:
        lines += ["_Pillar averages will appear once at least one company has a full 12-criterion score._"]
    lines += [""]

    lines += ["## 4. Inter-rater agreement", ""]
    if agreement:
        headers = ["Reviewer A", "Reviewer B", "Paired scores", "Exact agreement %", "Within-one agreement %", "Mean absolute difference"]
        table_rows = [
            [
                entry["first"],
                entry["second"],
                str(entry["n"]),
                _fmt(entry["exact_pct"]),
                _fmt(entry["within_one_pct"]),
                _fmt(entry["mean_abs_diff"], 2),
            ]
            for entry in agreement
        ]
        lines += _table(headers, table_rows)
        lines += [
            "",
            "Simple agreement statistics are shown; they are not chance-corrected. "
            "A second reviewer on a sample is recommended before publishing claims.",
            "",
        ]
    else:
        lines += [
            "No paired scores yet. Have a second reviewer independently score a sample "
            "(for example 20% of companies) to estimate agreement.",
            "",
        ]

    lines += ["## 5. Coverage notes", ""]
    lines.append(f"- Fully scored companies: {len(complete)} of {len(aggregates)}")
    lines.append(f"- Partially scored companies: {len(partial)} of {len(aggregates)}")
    lines.append(f"- Rubric criteria per company: {len(rubric)}")
    lines.append(f"- Total score rows: {len(rows)} (including any duplicate reviewers)")
    lines.append("")
    lines.append(
        "> Reminder: do not compare companies with different coverage as if they were "
        "equally assessed. Publish the rubric, evidence and limitations alongside any ranking."
    )
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _default_paths() -> Tuple[Path, Path, Path]:
    return (
        PROJECT_ROOT / "data" / "scores.csv",
        PROJECT_ROOT / "rubric.csv",
        PROJECT_ROOT / "outputs" / "summary.md",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and summarise HKEX climate-disclosure rubric scores."
    )
    parser.add_argument("--scores", type=Path, default=None, help="Path to scores CSV")
    parser.add_argument("--rubric", type=Path, default=None, help="Path to rubric CSV")
    parser.add_argument("--output", type=Path, default=None, help="Path to output Markdown file")
    parser.add_argument("--no-timestamp", action="store_true", help="Omit generation timestamp (for deterministic tests)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    default_scores, default_rubric, default_output = _default_paths()
    scores_path = args.scores or default_scores
    rubric_path = args.rubric or default_rubric
    output_path = args.output or default_output

    try:
        rubric = load_rubric(rubric_path)
        raw_rows = load_scores(scores_path)
    except DataError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    rows, errors = validate_scores(raw_rows, rubric)
    if errors:
        print("VALIDATION ERRORS:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    generated_at = None if args.no_timestamp else datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        display_scores_path = str(scores_path.resolve().relative_to(PROJECT_ROOT))
    except ValueError:
        display_scores_path = str(scores_path)
    markdown = build_markdown(
        rows,
        rubric,
        scores_path=display_scores_path,
        generated_at=generated_at,
    )

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: could not write {output_path}: {exc}", file=sys.stderr)
        return 2

    if not rows:
        print(f"No score rows yet. Wrote placeholder report to {output_path}")
    else:
        print(f"Wrote {output_path} ({len(rows)} score rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
