# LCA benchmark

[PatentLSBench](../README.md) · **English** | [简体中文](README.zh.md)

Identifying a handful of compounds worth advancing among the hundreds disclosed in a patent is a starting point for lead discovery and a routine and consequential decision in early drug discovery. Patents can disclose structure–activity relationships before they appear in journals. Medicinal chemists have long drawn on experience and cheminformatics heuristics to identify promising examples. Some Agents can now automate this analysis and produce a shortlist. Producing a shortlist leaves an open question: how can a team verify that the selected molecules have the activity and development potential to merit follow-up? This benchmark addresses that gap by **directly measuring whether an Agent can identify molecules worth advancing.**

This benchmark tests whether an Agent can analyze a core composition-of-matter patent, use its reported experimental results and structural information to recommend molecules worth pursuing, and give each molecule’s patent designation and corresponding structure or sequence.

We use **retrospective validation**. For each drug, the reference answer is the molecule that later advanced as a drug. We trace it back to its early composition-of-matter patent, and annotate the compound code or antibody name used in that patent along with the corresponding structure or sequence. At test time, the Agent receives only the patent. Using only the evidence disclosed in the patent at the time, can the Agent recommend the target molecule for follow-up and accurately identify its structure or sequence as disclosed in the patent?

[Test data](data/test.jsonl) · [Scoring](evaluation/README.md)

## Dataset overview

| Item | V1.0 |
| --- | --- |
| Core composition-of-matter patents / historical targets | 60 / 60 |
| Drug types | Small-molecule drugs / monoclonal antibodies |
| Drugs per type | 30 / 30 |
| Pages per PDF | 27–1,418 |

## Data fields

Each line of `data/test.jsonl` contains one publication and its reference fields.

| Field | Type | Meaning |
| --- | --- | --- |
| `publication_number` | string | Patent publication number |
| `patent_pdf_path` | string | Patent PDF path |
| `patent_pdf_pages` | integer | Page count of the supplied PDF |
| `pdf_sha256` | string | SHA-256 digest of the PDF |
| `drug_name_and_codes` | list[string] | Drug name or drug code |
| `molecule_type` | string | Either `small_molecule` or `antibody` |
| `patent_entity_count` | integer | Total number of compounds in a small-molecule patent or sequences in an antibody patent |
| `identity.candidate_codes` | list[string] | Identifier of the target molecule in the patent, such as an example name or compound code |
| `identity.sequence_ids` | object | Monoclonal antibody sequence types and their patent sequence identifiers (SEQ IDs) |
| `structure` | object | Isomeric SMILES and Standard InChIKey for a small molecule, or sequence types and their amino acid sequences for a monoclonal antibody. HC/LC denote full heavy/light chains, VH/VL their variable domains and CH/CL their constant regions. |
| `evidence_path` | string | Image showing where the target molecule’s structure or sequence appears in the patent |
| `evidence_sha256` | string | SHA-256 digest of the evidence image |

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

## Evaluation and reference scope

Rank candidates from highest to lowest priority. Calculate both hit rates using the first 10 candidates per patent (Top‑10), or all submitted candidates if fewer than 10.

- **Identity hit rate**: publications with a target identity match divided by all test publications. Match the patent example or compound designation for small molecules, or one approved combination of sequence roles and IDs for antibodies, including the clone when required.
- **Structure or sequence hit rate**: publications with correct extraction on an identity-matched candidate divided by publications with an identity hit. Compare canonical isomeric SMILES for small molecules. For antibodies, all sequences in a matched combination and any additional submitted annotated sequences must match residue by residue under their correct roles.

[Scoring rules and command](evaluation/README.md)

## License and disclaimer

Code and project documentation are licensed under [MIT](../LICENSE). Data, annotations and accompanying assets are licensed under [CC BY-NC 4.0](../LICENSE.data). Review the materials before relying on them and consult the [full disclaimer](../DISCLAIMER.md).

## Citation

```bibtex
@dataset{patsnap_lca_benchmark_2026,
  title   = {LCA benchmark},
  author  = {PatSnap},
  year    = {2026},
  version = {1.0},
  url     = {https://github.com/patsnap/PatentLSBench/tree/main/lca}
}
```
