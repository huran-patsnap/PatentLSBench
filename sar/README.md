# SAR Bench

[PatentLSBench](../README.md) · **English** | [简体中文](README.zh.md)

SAR Bench evaluates activity extraction and association with representative complete small-molecule structures from a single complete patent PDF. **V1.0** excludes Markush structures, fragments and indeterminate molecules from molecular identity evaluation. Preserve full combination-treatment context; macromolecular co-treatment identities are outside the current metric. Future coverage includes macromolecular SAR and more balanced dimensions.

[Test data](data/test.jsonl) · [Hugging Face](https://huggingface.co/datasets/PatSnap/sar-bench) · [Evaluation code](../evaluation/sar/README.md) · [Detailed criteria](../evaluation/sar/RUBRIC.md)

## Dataset overview

| V1.0 | Count |
| --- | ---: |
| Complete patent PDFs | 30 |
| Activity references | 2,672 |
| Distinct reference InChIKeys | 410 |
| Chinese / English PDFs | 15 / 15 |

## Data format

Each line in `data/test.jsonl` is one patent. `record_id`, `publication_number` and `language` identify the record; `pdf_path` is relative to this `sar/` directory. `pdf_sha256`, `pdf_bytes` and `pdf_page_count` describe that exact input. `ground_truth` is evaluator-only reference data.

The eight content fields are `SubstanceCode` (tested entity), `Indicator` (endpoint), `Value` (text retaining comparators, ranges and uncertainty), `Unit`, `ExperimentalModel`, `ExperimentalTarget`, `ExperimentalMethod` and `structures[].inchikey`. Each activity has an `activity_id`. `names` preserves source names and positions; `structures[].occurrences` binds each location to its molecular identity. A structure list does not define AND/OR or an exhaustive combination composition.

`Activity_position` contains activity evidence; `structures[].occurrences` contains structure evidence. `pageIndex` is the zero-based physical page of the supplied PDF. `bbox` is normalized `[x_min,y_min,x_max,y_max]` with a top-left origin. Activity boxes usually cover a table, paragraph or figure; several measurements can share one source region. This is not cell-level localization. Name references may be page-only (`bbox:null`). Missing scalars use `null` and missing lists use `[]`. Molecular references are InChIKeys; this release has no SMILES/MOL Gold files.

## Use the data

Run from the repository root:

```python
import json
from pathlib import Path

root = Path("sar")
records = [json.loads(line) for line in (root / "data/test.jsonl").read_text().splitlines()]
pdf_input = root / records[0]["pdf_path"]
references = records[0]["ground_truth"]
```

## Task instruction

Supply one complete PDF and instruct the evaluated system to:

- Extract all in-scope activity measurements, retaining distinct tested entities, groups, endpoints, time points and table columns.
- Associate each measurement with source-supported complete small-molecule representatives. Preserve combination and co-treatment context; antibody or other macromolecular identities are outside this molecular target.
- Preserve value comparators, ranges, qualitative categories and uncertainty, plus the system, target and method details needed to distinguish measurements.
- Return full Standard InChIKeys and optionally source-supported isomeric SMILES. Both must agree when supplied together; a complete SMILES-only graph may be converted to its standard Key, without scoring SMILES as a ninth field. Do not invent identities, instantiate R groups, strip salts by default or infer unspecified stereochemistry.
- Supply separate activity and structure locations. Activity boxes cover the source table/continuation, paragraph or figure; `value_source` identifies the actual row, column, group or time point. Use physical PDF page indices and normalized boxes.
- Return strict JSON in the following shape. Activity text fields, SMILES and InChIKeys are nonempty strings or `null`; page indices are integers or `null`, boxes are four-number arrays or `null`, and missing lists are `[]`. Null values illustrate the carrier; actual results contain source-supported content. Return no Markdown fences, prose, duplicate keys, NaN or Infinity. Do not access evaluation references.

```json
{
  "items": [
    {
      "substance_code": null,
      "indicator": null,
      "value": null,
      "unit": null,
      "experimental_subject": null,
      "experimental_target": null,
      "experimental_method": null,
      "value_source": null,
      "structure": {
        "components": [
          {
            "inchikey": null,
            "smiles": null,
            "pageIndex": null,
            "bbox": null
          }
        ]
      },
      "activity_location": [
        {
          "pageIndex": null,
          "bbox": null
        }
      ]
    }
  ]
}
```

Keep chemical candidates on their own measurement. Repeated occurrences retain their own page and box; never splice locations from different occurrences. Return `{"items":[]}` when no in-scope measurement is extracted.

## Evaluation

Report the eight content fields, joint correctness across applicable fields and the two provenance dimensions separately. See the [Rubric](../evaluation/sar/RUBRIC.md) for reference coverage, correspondence, detailed criteria and adjudication, and the [evaluation guide](../evaluation/sar/README.md) for execution.

## License and Disclaimer

Code and documentation use [MIT](../LICENSE); data, annotations and assets use [CC BY-NC 4.0](../LICENSE.data), subject to third-party rights and separate terms. Materials may contain errors or omissions and do not constitute legal, patent, medical or regulatory advice. Review and validate them before relying on them; see the [full disclaimer](../DISCLAIMER.md).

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
