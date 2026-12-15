"""Tests for the HKEX climate-disclosure scoring helper."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import score  # noqa: E402


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rubric = score.load_rubric(ROOT / "rubric.csv")

    def make_row(self, criterion_id: str, value: int, *, company: str = "Acme", reviewer: str = "A", **overrides):
        pillar = overrides.pop("pillar", self.rubric.get(criterion_id, {}).get("pillar", "governance"))
        row = {
            "company": company,
            "stock_code": "0001",
            "sector": "Industrials",
            "fiscal_year": "2026",
            "report_url": "https://example.com/report.pdf",
            "pillar": pillar,
            "criterion_id": criterion_id,
            "score": str(value),
            "evidence": "Quoted evidence.",
            "source_ref": "p. 1",
            "reviewer": reviewer,
            "review_date": "2027-01-15",
            "notes": "",
        }
        row.update(overrides)
        return row

    def all_rows(self, default: int = 3, **kwargs):
        return [self.make_row(cid, default, **kwargs) for cid in self.rubric]

    # ------------------------------------------------------------------
    # Rubric and validation
    # ------------------------------------------------------------------
    def test_rubric_has_12_criteria_and_four_pillars(self):
        self.assertEqual(len(self.rubric), 12)
        counts = {pillar: 0 for pillar in score.PILLARS}
        for meta in self.rubric.values():
            counts[meta["pillar"]] += 1
        self.assertEqual(
            counts,
            {
                "governance": 3,
                "strategy": 3,
                "risk_management": 2,
                "metrics_targets": 4,
            },
        )

    def test_valid_rows_parse_score_as_int(self):
        raw = [self.make_row("GOV-1", 2)]
        rows, errors = score.validate_scores(raw, self.rubric)
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["score"], 2)

    def test_invalid_score_is_rejected(self):
        raw = [self.make_row("GOV-1", 4)]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("outside 0-3" in message for message in errors))

    def test_non_integer_score_is_rejected(self):
        raw = [self.make_row("GOV-1", 2, score="two")]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("must be an integer" in message for message in errors))

    def test_unknown_criterion_is_rejected(self):
        raw = [self.make_row("NOPE-1", 2, pillar="governance")]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("unknown criterion_id" in message for message in errors))

    def test_wrong_pillar_is_rejected(self):
        raw = [self.make_row("GOV-1", 2, pillar="strategy")]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("belongs to pillar" in message for message in errors))

    def test_duplicate_reviewer_score_is_rejected(self):
        raw = [self.make_row("GOV-1", 2), self.make_row("GOV-1", 3)]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("duplicate score" in message for message in errors))

    def test_evidence_required_for_positive_score(self):
        raw = [self.make_row("GOV-1", 2, evidence="")]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("evidence is required" in message for message in errors))

    def test_zero_score_can_have_no_evidence(self):
        raw = [self.make_row("GOV-1", 0, evidence="")]
        rows, errors = score.validate_scores(raw, self.rubric)
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["score"], 0)

    def test_source_ref_is_required(self):
        raw = [self.make_row("GOV-1", 2, source_ref="")]
        _, errors = score.validate_scores(raw, self.rubric)
        self.assertTrue(any("source_ref is required" in message for message in errors))

    # ------------------------------------------------------------------
    # Aggregation
    # ------------------------------------------------------------------
    def test_full_scores_aggregate(self):
        rows, errors = score.validate_scores(self.all_rows(3), self.rubric)
        self.assertEqual(errors, [])
        aggregates = score.aggregate(rows, self.rubric)
        self.assertEqual(len(aggregates), 1)
        item = aggregates[0]
        self.assertTrue(item["complete"])
        self.assertEqual(item["total_score"], 36)
        self.assertEqual(item["full_pct"], 100.0)
        self.assertEqual(item["pillars"]["governance"]["pct"], 100.0)

    def test_partial_company_is_flagged(self):
        rows, errors = score.validate_scores([self.make_row("GOV-1", 2)], self.rubric)
        self.assertEqual(errors, [])
        item = score.aggregate(rows, self.rubric)[0]
        self.assertFalse(item["complete"])
        self.assertEqual(item["criteria_scored"], 1)
        self.assertAlmostEqual(item["score_pct"], 2 / 3 * 100, places=1)
        self.assertAlmostEqual(item["full_pct"], 2 / 36 * 100, places=1)

    def test_multiple_reviewers_use_mean(self):
        raw = [
            self.make_row("GOV-1", 2, reviewer="A"),
            self.make_row("GOV-1", 3, reviewer="B"),
        ]
        rows, errors = score.validate_scores(raw, self.rubric)
        self.assertEqual(errors, [])
        item = score.aggregate(rows, self.rubric)[0]
        self.assertAlmostEqual(item["total_score"], 2.5)

    def test_inter_rater_agreement(self):
        raw = []
        for cid, first, second in [("GOV-1", 2, 2), ("GOV-2", 3, 3), ("GOV-3", 1, 2), ("STR-1", 0, 2)]:
            raw.append(self.make_row(cid, first, reviewer="A"))
            raw.append(self.make_row(cid, second, reviewer="B"))
        rows, errors = score.validate_scores(raw, self.rubric)
        self.assertEqual(errors, [])
        agreement = score.inter_rater_agreement(rows)
        self.assertEqual(len(agreement), 1)
        entry = agreement[0]
        self.assertEqual(entry["n"], 4)
        self.assertEqual(entry["exact_pct"], 50.0)
        self.assertEqual(entry["within_one_pct"], 75.0)
        self.assertEqual(entry["mean_abs_diff"], 0.75)

    # ------------------------------------------------------------------
    # Markdown
    # ------------------------------------------------------------------
    def test_markdown_contains_sections_and_disclaimer(self):
        rows, _ = score.validate_scores(self.all_rows(2), self.rubric)
        markdown = score.build_markdown(rows, self.rubric, generated_at="2027-01-01 00:00")
        self.assertIn("# HKEX Climate Disclosure Radar", markdown)
        self.assertIn("Fully scored companies", markdown)
        self.assertIn("not a legal compliance determination", markdown)
        self.assertIn("Acme", markdown)

    def test_markdown_handles_empty_rows(self):
        markdown = score.build_markdown([], self.rubric, generated_at="2027-01-01 00:00")
        self.assertIn("No scores yet", markdown)
        self.assertIn("not investment advice", markdown)

    # ------------------------------------------------------------------
    # CLI
    # ------------------------------------------------------------------
    def test_cli_writes_summary(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            scores_path = temp / "scores.csv"
            output_path = temp / "summary.md"
            with scores_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=score.SCORE_COLUMNS)
                writer.writeheader()
                writer.writerows(self.all_rows(3))
            exit_code = score.main(
                [
                    "--scores",
                    str(scores_path),
                    "--rubric",
                    str(ROOT / "rubric.csv"),
                    "--output",
                    str(output_path),
                    "--no-timestamp",
                ]
            )
            self.assertEqual(exit_code, 0)
            text = output_path.read_text(encoding="utf-8")
            self.assertIn("Acme", text)
            self.assertIn("100.0", text)

    def test_cli_returns_nonzero_for_invalid_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            scores_path = temp / "scores.csv"
            output_path = temp / "summary.md"
            with scores_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=score.SCORE_COLUMNS)
                writer.writeheader()
                writer.writerow(self.make_row("GOV-1", 9))
            exit_code = score.main(
                [
                    "--scores",
                    str(scores_path),
                    "--rubric",
                    str(ROOT / "rubric.csv"),
                    "--output",
                    str(output_path),
                    "--no-timestamp",
                ]
            )
            self.assertEqual(exit_code, 1)
            self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
