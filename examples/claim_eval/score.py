"""Score paired claim-verification predictions offline (Python 3.10+).

Run: python examples/claim_eval/score.py predictions.jsonl

Use one JSON object per line. Each pair must contain one claim supported by
its source and one claim not supported by that same source. Gold labels are
"supported" and "unsupported"; predictions may also be "abstain". For example:

{"pair_id":"demo","gold":"supported","prediction":"supported"}
{"pair_id":"demo","gold":"unsupported","prediction":"abstain"}

Use the same hand-labeled pairs to compare two verification strategies. This
script scores verdicts; it does not retrieve sources or judge support itself.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

GOLD_LABELS = ("supported", "unsupported")
PREDICTIONS = (*GOLD_LABELS, "abstain")


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def score(lines: Iterable[str]) -> dict[str, int | float | None]:
    """Compute coverage, false support, and strict pair accuracy from JSONL."""
    pairs: dict[str, dict[str, str]] = {}
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"line {line_number}: invalid JSON") from error
        if not isinstance(row, dict):
            raise ValueError(f"line {line_number}: expected a JSON object")
        pair_id = row.get("pair_id")
        if not isinstance(pair_id, str) or not pair_id.strip():
            raise ValueError(f"line {line_number}: pair_id must be a nonempty string")
        gold, prediction = row.get("gold"), row.get("prediction")
        if gold not in GOLD_LABELS or prediction not in PREDICTIONS:
            raise ValueError(f"line {line_number}: invalid gold or prediction label")
        pair = pairs.setdefault(pair_id, {})
        if gold in pair:
            raise ValueError(f"line {line_number}: duplicate {gold} row for {pair_id!r}")
        pair[gold] = prediction

    if not pairs:
        raise ValueError("no claim pairs found")

    answered = correct = false_supports = correct_pairs = 0
    for pair_id, pair in pairs.items():
        if len(pair) != 2:
            raise ValueError(f"pair {pair_id!r} needs one row for each gold label")
        answered += sum(prediction != "abstain" for prediction in pair.values())
        pair_correct = sum(gold == prediction for gold, prediction in pair.items())
        correct += pair_correct
        false_supports += pair["unsupported"] == "supported"
        correct_pairs += pair_correct == 2

    n_pairs = len(pairs)
    return {
        "pairs": n_pairs,
        "claims": 2 * n_pairs,
        # Abstentions reduce coverage and count against strict pair accuracy.
        "coverage": _ratio(answered, 2 * n_pairs),
        "accuracy_when_answered": _ratio(correct, answered),
        "false_support_rate": _ratio(false_supports, n_pairs),
        "strict_pair_accuracy": _ratio(correct_pairs, n_pairs),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("predictions", type=Path, help="JSONL file with labeled predictions")
    args = parser.parse_args()
    try:
        with args.predictions.open(encoding="utf-8") as predictions:
            metrics = score(predictions)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
