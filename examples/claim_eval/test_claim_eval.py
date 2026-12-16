"""Offline unit and CLI tests for the paired claim evaluation example."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from score import score


def row(pair_id, gold, prediction):
    return json.dumps({"pair_id": pair_id, "gold": gold, "prediction": prediction})


class ClaimEvaluationTests(unittest.TestCase):
    def test_one_correct_pair_one_false_support_and_one_abstention(self):
        rows = [
            row("bad", "unsupported", "supported"),
            row("good", "supported", "supported"),
            row("bad", "supported", "abstain"),
            row("good", "unsupported", "unsupported"),
        ]
        self.assertEqual(
            score(rows),
            {
                "pairs": 2,
                "claims": 4,
                "coverage": 0.75,
                "accuracy_when_answered": 2 / 3,
                "false_support_rate": 0.5,
                "strict_pair_accuracy": 0.5,
            },
        )

    def test_all_abstentions(self):
        result = score([
            row("demo", "supported", "abstain"),
            row("demo", "unsupported", "abstain"),
        ])
        self.assertIsNone(result["accuracy_when_answered"])
        self.assertEqual(result["coverage"], 0)
        self.assertEqual(result["strict_pair_accuracy"], 0)

    def test_missing_pair_member(self):
        with self.assertRaisesRegex(ValueError, "needs one row"):
            score([row("demo", "supported", "supported")])

    def test_duplicate_pair_member(self):
        same = row("demo", "supported", "supported")
        with self.assertRaisesRegex(ValueError, "line 2: duplicate"):
            score([same, same])

    def test_invalid_label_and_malformed_json(self):
        with self.assertRaisesRegex(ValueError, "line 1: invalid gold or prediction"):
            score([row("demo", "supported", "maybe")])
        with self.assertRaisesRegex(ValueError, "line 2: invalid JSON"):
            score(["", "{"])
        with self.assertRaisesRegex(ValueError, "no claim pairs found"):
            score(["", " "])

    def test_cli(self):
        script = Path(__file__).with_name("score.py")
        with tempfile.TemporaryDirectory() as directory:
            predictions = Path(directory) / "predictions.jsonl"
            predictions.write_text(
                row("demo", "supported", "supported") + "\n"
                + row("demo", "unsupported", "unsupported") + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(script), str(predictions)],
                check=True, text=True, capture_output=True,
            )
            self.assertEqual(json.loads(result.stdout)["strict_pair_accuracy"], 1)
            predictions.write_text("{", encoding="utf-8")
            error = subprocess.run(
                [sys.executable, str(script), str(predictions)],
                text=True, capture_output=True,
            )
            self.assertEqual(error.returncode, 2)
            self.assertIn("line 1: invalid JSON", error.stderr)
