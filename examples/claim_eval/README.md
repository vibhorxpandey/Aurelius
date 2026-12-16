# Paired claim verification evaluation

Use this offline example to compare two verification strategies on the same cases.
For each pair, write one claim supported by a source and one minimally changed
claim the same source does not support. Keep the source fixed and record both
verdicts from each strategy. No Aurelius installation or API key is required to
score the verdicts.

## Run

Save rows like these to a UTF-8 JSONL file (one JSON object per line). The two
example verdicts are synthetic and do not represent a model result.

```jsonl
{"pair_id":"example-01","gold":"supported","prediction":"supported"}
{"pair_id":"example-01","gold":"unsupported","prediction":"abstain"}
```

```sh
python examples/claim_eval/score.py predictions.jsonl
python -m unittest discover -s examples/claim_eval -v
```

## Read the scores

- **Coverage:** answered claims divided by all claims.
- **Accuracy when answered:** correct verdicts divided by answered claims, or
  `null` if the verifier abstains on every claim.
- **False support rate:** unsupported claims called supported, divided by all
  unsupported claims. Compare this alongside coverage so abstaining more is not
  mistaken for a better verifier.
- **Strict pair accuracy:** fraction of pairs with both verdicts correct.
  Abstaining on either member means the pair is not counted as correct.

Keep the gold labels and pair IDs identical across prediction files. The scorer
checks that each file contains exactly one supported and one unsupported row per
pair. It does not check whether the inputs to the strategies used the same source
or whether the gold labels are right.
