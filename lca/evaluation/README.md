# Evaluate LCA predictions

**English** | [简体中文](README.zh.md)

Run from the repository root with Python 3.10+ and RDKit (`python -m pip install rdkit`).

```sh
python lca/evaluation/score.py predictions.jsonl --output scores.json
```

Use one JSON object per publication with a `candidates` array. The following is a synthetic format example. Substitute an actual test publication number.

```json
{"publication_number":"EXAMPLE","candidates":[{"candidate_code":"Compound 7","structure":{"smiles":"CCO"},"rationale":"Comparative evidence and physical PDF page citation"}]}
```

For an antibody, provide `sequence_ids` and `structure` on the **same candidate**. Both are objects keyed by chain/domain, e.g. `{"VH":"SEQ ID NO. 12","VL":"SEQ ID NO. 14"}` for IDs and the corresponding full amino acid strings for structure. Submit one patent designation per candidate. Order `candidates` from highest to lowest priority. The scorer evaluates the first 10 entries (Top‑10), or all entries if fewer than 10. Repeated entries occupy slots. Each publication can contribute at most one hit per metric. Missing publications count as misses. Duplicate publication rows and unknown publications raise an error.

## Two-stage matching

1. **Identity.** For small molecules, accept any annotated patent example or compound code. Labels use Unicode NFKC, case folding and whitespace normalization. For antibodies, require the correct SEQ ID for every annotated chain or domain. Role labels are case-sensitive. IDs accept integers and strings such as `"12"` or `"SEQ ID NO. 12"`. An antibody clone name is useful for review and optional for scoring. A clone name alone cannot establish sequence identity.
2. **Extraction.** Only an identity-matched candidate is eligible. For a small molecule, parse the submitted and reference SMILES with RDKit and compare their canonical isomeric SMILES. Equivalent atom orderings compare equal. Stereochemistry and disconnected components are retained. For antibodies, compare each annotated role's full amino acid string residue by residue, allowing differences in case and whitespace. Extra roles fall outside the annotation. Identity and extracted values must occur together on one recommendation.

Calculate two metrics overall and by modality. `identity_hit_rate` divides publications with an identity hit by all test publications in the group. `structure_sequence_hit_rate` divides publications with a correct structure or complete sequence match on an identity-matched candidate by publications with an identity hit. A zero denominator gives null. Missing publications count as identity misses.
