# SAR Bench

[PatentLSBench](../README.md) · **English** | [简体中文](README.zh.md)

SAR Bench evaluates extraction of activity measurements and their association with representative molecular structures from a **single complete patent PDF**. **V1.0 covers small-molecule SAR with complete molecular structures.** Markush structures, unresolved variable structures and fragments are outside this release's molecular scope.

[Test data](data/test.jsonl) · [Hugging Face](https://huggingface.co/datasets/PatSnap/sar-bench) · [Task instruction](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/task_instruction.en.txt) · [Prediction format](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/prediction_schema.json) · [Evaluation rules](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/README.md)

## Dataset overview

| Property | V1.0 |
| --- | ---: |
| Patent PDF inputs | 30 |
| Activity-reference records | 2,672 |
| Distinct reference InChIKeys | 410 |
| Chinese / English PDFs | 15 / 15 |

The PDFs span AU, CA, CN, EP, US and WO publications. One PDF is one independent input; a molecular structure may be associated with multiple measurements. Reference counts therefore differ from distinct-structure counts.

## Data format

Each line in [`data/test.jsonl`](data/test.jsonl) is a patent record. `record_id` identifies the record; `publication_number` identifies the patent; `language` is `zh` or `en`. `pdf_path` is relative to this `sar/` directory. `pdf_sha256`, `pdf_bytes` and `pdf_page_count` describe that exact input file. `ground_truth` contains its activity references.

The main evaluation covers eight content fields:

| Field | Meaning |
| --- | --- |
| `SubstanceCode` | Tested compound or substance designation |
| `Indicator` | Measured activity or experimental endpoint |
| `Value` | Result as text, preserving comparators, ranges and uncertainty |
| `Unit` | Measurement unit |
| `ExperimentalModel` | Experimental system, cell line, organism or subject |
| `ExperimentalTarget` | Molecular or biological target |
| `ExperimentalMethod` | Assay or measurement method |
| `structures[].inchikey` | Complete Standard InChIKey of the associated representative molecular structure |

Each activity has an `activity_id`. `names` contains source-name aliases and any supplied name positions. Each linked structure contains its `SubstanceCode`, `inchikey` and `occurrences`; every occurrence retains its own `pageIndex`, `bbox` and names. Repeated occurrences are alternative evidence for that structure, not additional measurements. For combination or co-treatment experiments, preserve the complete experimental group and co-treatment context as text. Molecular identity is evaluated only against the supplied representative complete small-molecule references; macromolecular co-treatments such as antibodies are outside the current identity metric. The structure array alone does not encode an AND/OR relationship.

`Activity_position` gives activity evidence. `structures[].occurrences` supplies **Structure_position** for the linked molecular identity. The two location dimensions are evaluated separately from the eight content fields. `pageIndex` is the zero-based physical page of the distributed PDF. `bbox` is `[x_min, y_min, x_max, y_max]`, normalized to `[0,1]`, with the origin at the upper left. A page-only name reference with `bbox: null` is not a geometric box.

Activity reference boxes usually cover a source table, paragraph or figure region; multiple measurements may share a box. Geometric traceability measures localization of that source region, rather than exact table-cell or row/column accuracy. Use comparable source-region boxes and distinguish individual measurements through semantic evidence and `value_source`.

Missing scalar references use `null`; missing lists use `[]`. This release supplies InChIKey molecular references, without SMILES or MOL reference files.

## Use the data

From the repository root:

```python
import json
from pathlib import Path

root = Path("sar")
with (root / "data/test.jsonl").open(encoding="utf-8") as stream:
    records = [json.loads(line) for line in stream if line.strip()]
pdf_input = root / records[0]["pdf_path"]
references = records[0]["ground_truth"]
```

Give the evaluated system the complete PDF and [task instruction](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/task_instruction.en.txt). Keep `ground_truth` separate from model requests. The [prediction schema and example](https://huggingface.co/datasets/PatSnap/sar-bench/tree/main/evaluation) define strict JSON output, including the activity fields, structure identities and separate source locations. SMILES may be submitted to derive an InChIKey; it is not a ninth content field.

## Evaluation and reference scope

Match measurements one to one within each patent and keep that correspondence fixed across fields. Report precision, recall and F1 for each of the eight content fields and joint record correctness across applicable content fields. State the applicable reference and prediction denominators for each field; not every reference record supplies all eight fields. Fields missing on both sides do not earn a field true positive. Report activity and structure traceability separately. Molecular identity uses the full Standard InChIKey. Geometric traceability requires the same physical page and **IoU > 0.7**; semantic source agreement alone does not establish geometric accuracy. See the [field rules and evaluation protocol](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/README.md) for applicability, unit conversion, combinations and aggregation.

The supplied references define the current evaluation coverage; they are **not an exhaustive manually verified inventory of every measurement in each PDF**. Check unmatched predictions against the original PDF before deciding whether they are errors or correct measurements beyond reference coverage. An absent reference does not establish absence of activity. Report unresolved cases and their adjudication; missing reference fields do not automatically make a supported prediction wrong.

The semantic rules and reference Judge prompts support reproducible review. Automated semantic decisions require independent validation and human adjudication of uncertain cases; the supplied prompts do not establish a validated automatic accuracy score. Compare systems under the same rules, reference revision and adjudication policy.

## Future coverage

Future releases will extend to **macromolecular SAR** and provide more balanced dataset dimensions.

## License and Disclaimer

Code and project documentation use the [MIT License](../LICENSE). This dataset, its annotations and accompanying assets use [CC BY-NC 4.0](../LICENSE.data). Third-party materials retain their applicable rights and separate terms.

The dataset and related outputs may contain errors or omissions and do not constitute legal, patent, medical or regulatory advice or professional certification. Review and validate them before relying on them; see the [full disclaimer](../DISCLAIMER.md).

## Citation

```bibtex
@dataset{patsnap_sar_bench_2026,
  title   = {SAR Bench},
  author  = {{PatSnap}},
  year    = {2026},
  version = {1.0},
  url     = {https://huggingface.co/datasets/PatSnap/sar-bench}
}
```
