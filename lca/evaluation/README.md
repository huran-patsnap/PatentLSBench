# Evaluate LCA predictions

**English** | [简体中文](README.zh.md)

Run from the repository root with Python 3.10+ and RDKit (`python -m pip install rdkit`).

```sh
python lca/evaluation/score.py predictions.jsonl --output scores.json
```

Use one JSON object per publication with a `candidates` array. Use the full patent publication number from the test set, including its kind code (B2 in this example).

```json
{"publication_number":"US9517988B2","candidates":[{"candidate_code":"Compound 16","structure":{"smiles":"C[C@H](C1CC1)C2=CC=CC(=C2O)C(C)C"}}]}
```

For an antibody, provide `sequence_ids` and `structure` on the **same candidate**. Both are objects keyed by chain/domain, e.g. `{"VH":"SEQ ID NO. 12","VL":"SEQ ID NO. 14"}` for IDs and the corresponding full amino acid strings for structure. Submit one patent designation per candidate. Order `candidates` from highest to lowest priority. The scorer evaluates the first 10 entries (Top‑10), or all entries if fewer than 10. Repeated entries occupy slots. Each publication can contribute at most one hit per metric. Missing publications count as misses. Duplicate publication rows and unknown publications raise an error.

## Two-stage matching

1. **Hit Rate@10**. For chemical drugs, match an annotated example or compound code. For antibodies, submit a patent antibody name or clone designation from `target.candidate_codes` in the prediction’s `candidate_code`. Matching uses Unicode NFKC normalization, case folding and whitespace normalization.
2. **Structure Accuracy**. For candidates with an identity hit, check the structure against the `structure` field. For a chemical drug, parse the submitted and reference SMILES with RDKit and compare their canonical isomeric SMILES. Equivalent atom orderings compare equal. Stereochemistry and disconnected components are retained. If the patent discloses both full-length chains of the target antibody, report the full heavy chain (HC) and full light chain (LC). Only when that full-length pair is unavailable, report the paired heavy- and light-chain variable regions (VH and VL). The same candidate must supply exactly the two annotated roles and match both SEQ IDs and both amino acid sequences. Sequence comparison ignores case and whitespace.

Calculate both metrics overall and separately for chemical drugs and antibodies. Each publication contributes at most once to each metric.

| Metric | Numerator | Denominator |
|---|---|---|
| Hit Rate@10 | Publications where at least one of the first 10 candidates matches the patent identity of the manually annotated molecule | All test publications in the group |
| Structure Accuracy | Publications with at least one candidate that matches the annotated molecule’s patent identity and supplies the correct structure | Publications with an identity hit in the group |

The corresponding output fields are `identity_hit_rate` and `structure_sequence_hit_rate`, respectively.

For example, suppose 40 of 60 publications have an identity hit, and 20 of those have a matching candidate with the correct structure or annotated sequence pair. The rates are 40/60 (66.7%) and 20/40 (50%). A zero denominator gives `null`.
