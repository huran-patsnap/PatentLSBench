# LCA-bench

[PatentLSBench](../README.md) · **English** | [简体中文](README.zh.md)

LCA-bench evaluates whether an AI Agent can identify candidates worth pursuing among the molecules disclosed in a patent. The test set contains 60 patents, with 30 chemical drug patents and 30 antibody patents. For each patent, we annotate the molecule that later advanced in development, recording its identifier and structure as disclosed in the patent to establish the reference answer. The AI Agent receives only the original patent. We evaluate whether it can use the evidence available at the time to include that molecule in its candidate list and accurately recover the molecular structure disclosed in the patent.

[Test data](data/test.jsonl) · [Scoring](evaluation/README.md)

## Dataset overview

| Item | Details |
| --- | --- |
| Core composition-of-matter patents | 60 |
| Drug types | Chemical drugs (30 patents) and antibodies (30 patents) |
| Average number of compounds per chemical drug patent | 1,530.8 |
| Average number of sequences per antibody patent | 84.2 |
| Data license | [CC BY-NC 4.0](../LICENSE.data) |

## Data fields

Each line of `data/test.jsonl` contains one publication and its reference fields.

| Field | Type | Meaning |
| --- | --- | --- |
| `publication_number` | string | Patent publication number |
| `patent_pdf_path` | string | Patent PDF path |
| `patent_pdf_pages` | integer | PDF page count |
| `drug_name_and_codes` | list[string] | Drug name or development code of the annotated molecule |
| `molecule_type` | string | Type of annotated molecule (chemical drug or antibody) |
| `patent_entity_count` | integer | Total number of compounds in a chemical drug patent or sequences in an antibody patent |
| `target.candidate_codes` | list[string] | Identifiers for the annotated molecule in this patent, such as an example number, compound code or antibody name |
| `target.sequence_ids` | object | Sequence types of the annotated molecule and their corresponding sequence identifiers (SEQ IDs) in this patent |
| `structure` | object | Isomeric SMILES and Standard InChIKey for a chemical drug, or sequence types and their amino acid sequences for an antibody. If the patent discloses both full-length chains of the target antibody, report the full heavy chain (HC) and full light chain (LC). Only when that full-length pair is unavailable, report the paired heavy- and light-chain variable regions (VH and VL). |
| `evidence_path` | string | Image showing where the annotated molecule’s structure appears in the patent |

## Quick start

```python
import json
from pathlib import Path

root = Path("lca")
with (root / "data/test.jsonl").open(encoding="utf-8") as stream:
    tasks = [json.loads(line) for line in stream if line.strip()]
pdf = root / tasks[0]["patent_pdf_path"]
print(len(tasks), pdf.is_file())  # 60 True
```

## Evaluation metrics

| Metric | What it measures |
| --- | --- |
| Hit Rate@10 | Share of test patents whose first 10 candidates include the manually annotated molecule, matched by patent example or compound code for chemical drugs and by patent antibody name or clone designation for antibodies. |
| Structure Accuracy | Accuracy of structure identification for the annotated molecule, assessed against `structure` for chemical drugs and against the sequence roles, IDs in `target.sequence_ids`, and sequences in `structure` for antibodies. |

[Scoring guide](evaluation/README.md)

## License and disclaimer

Code and project documentation are licensed under [MIT](../LICENSE). Data, annotations and accompanying assets are licensed under [CC BY-NC 4.0](../LICENSE.data). Review the materials before relying on them and consult the [full disclaimer](../DISCLAIMER.md).

## Citation

```bibtex
@dataset{patsnap_lca_bench_2026,
  title   = {LCA-bench},
  author  = {PatSnap},
  year    = {2026},
  version = {1.0},
  url     = {https://github.com/patsnap/PatentLSBench/tree/main/lca}
}
```
