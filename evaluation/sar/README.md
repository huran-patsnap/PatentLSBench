# SAR evaluation V1.0

**English** | [简体中文](README.zh.md)

[Task and prediction format](../../sar/README.md#task-instruction) · [Rubric: 64 atomic criteria](RUBRIC.md)

The evaluator operates on one patent at a time. It reads strict JSON predictions, fixes a one-to-one assignment from source-reviewed correspondence, then scores fields and provenance. It makes no model calls. Response-format errors raise ValueError; retain failed inputs in reporting rather than silently reducing the reference population. Semantic review requires independent validation and adjudication; the included behavior tests do not establish LLM Judge accuracy.

## Run

Tested with Python 3.11. From the repository root:

```bash
pip install -r evaluation/sar/requirements.txt
cd evaluation/sar
python -m unittest -v test_evaluate
```

Use the PDF and references for the same patent. The correspondence, field-review and evidence files are produced under the [Rubric](RUBRIC.md); they are not reference answers passed to the tested system.

```python
import json
from pathlib import Path
from evaluate import read_predictions, match_records, score_records

case = json.loads(Path("../../sar/data/test.jsonl").read_text().splitlines()[0])
predictions = read_predictions(
    Path("predictions.json").read_text(),
    page_count=case["pdf_page_count"],
)
references = case["ground_truth"]
evidence = json.loads(Path("evidence.json").read_text())
alignment = match_records(
    predictions, references,
    json.loads(Path("correspondence.json").read_text()),
    evidence,
)
report = score_records(
    predictions, references, alignment,
    json.loads(Path("field_review.json").read_text()),
    evidence,
    page_count=case["pdf_page_count"],
)
print(json.dumps(report, ensure_ascii=False, indent=2))
```

## Results

The three public functions are `read_predictions`, `match_records` and `score_records`. Chemical consistency, field applicability and counting are handled inside scoring. Invalid molecular graphs remain on their measurement and cannot disappear from the prediction denominator.

`matched_pairs` reports decisions; `chemical_errors` gives item-level diagnostics. If correspondence, field decisions or unmatched predictions need review, status is `pending_adjudication` and `metrics` is `null`. A potentially correct extra measurement is not automatically a false positive. A complete locator outside the published reference coverage also remains unresolved unless source review establishes an error. A correct alternative occurrence requires verified reference geometry and fresh alignment. Update source-supported references or reviews when needed; do not force a result merely to obtain a score.

Once adjudicated, `metrics.fields` reports TP/FP/FN and P/R/F1 for eight content and two provenance fields. `metrics.record` reports joint correctness across applicable content fields. Both-missing fields are not applicable and yield no TP. Each zero-denominator ratio is `null`; counts remain available. For micro aggregation across patents, sum TP/FP/FN before computing ratios. These are field/record metrics, not a sum over the 64 criteria.

Data and references use [CC BY-NC 4.0](../../LICENSE.data). Code and documentation use [MIT](../../LICENSE); see the [disclaimer](../../DISCLAIMER.md).
