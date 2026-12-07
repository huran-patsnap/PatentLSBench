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

1. **Identity.** For small molecules, accept any annotated patent example or compound code. Labels use Unicode NFKC, case folding and whitespace normalization. For antibodies, match all roles and SEQ IDs in any one combination listed below. Some combinations also require the indicated clone code.
2. **Extraction.** Only an identity-matched candidate is eligible. For a small molecule, parse the submitted and reference SMILES with RDKit and compare their canonical isomeric SMILES. Equivalent atom orderings compare equal. Stereochemistry and disconnected components are retained. Within the same candidate, every sequence in a matched combination and every additional submitted sequence for an annotated role must match residue by residue, ignoring case and whitespace.

Calculate both hit rates overall and separately for small molecules and antibodies. Each publication contributes at most once to each metric.

| Metric | Numerator | Denominator |
|---|---|---|
| Identity hit rate (`identity_hit_rate`) | Publications with at least one identity match among the first 10 candidates | All test publications in the group |
| Structure or sequence hit rate (`structure_sequence_hit_rate`) | Publications with at least one candidate that matches the identity and supplies the correct structure or sequence combination | Publications with an identity hit in the group |

For example, suppose 40 of 60 publications have an identity hit, and 20 of those have a matching candidate with the correct structure or complete sequence combination. The rates are 40/60 (66.7%) and 20/40 (50%). A zero denominator gives `null`.

## Matching rules for the 30 antibodies

The scorer reads [antibody_rules.json](antibody_rules.json) from its own directory. It looks up the rule by publication number and checks the submitted IDs and sequences against the target record in the main JSONL file.

- `without_clone` lists combinations that identify the target from the numbered sequences alone. A candidate earns an identity hit by supplying all sequence roles and their IDs in any one combination. If supplied, `candidate_code` must also match the target.
- `with_clone` lists combinations shared by distinct antibody variants. When using one of these combinations, the same candidate must also supply one of the publication’s `required_codes` in `candidate_code` to distinguish the target. This applies to eight combinations across five publications.
- For example, Denrakibart’s VH 46 + VL 62 requires `C17B302`. The alternative VH 46 + LC 68 identifies the target on its own, so the code is optional for that combination.

In the table, slashes separate alternatives and plus signs join IDs required on the same candidate. Additional IDs for annotated roles must also match. Submitting a role and ID explicitly excluded by that publication’s `excluded_ids` invalidates the identity match.

| Drug | Patent | No clone required | Clone also required | Clone code |
|---|---|---|---|---|
| [Abazistobart](https://patents.google.com/patent/US11254746B2/en) | US11254746B2 | HC 8 + LC 10 / VH 7 + VL 9 / HC 8 + VL 9 / VH 7 + LC 10 | — | mAb1-25-Humanized |
| [Adebrelimab](https://patents.google.com/patent/US10815304B2/en) | US10815304B2 | HC 34 + LC 36 / VH 28 + VL 29 / HC 34 + VL 29 / VH 28 + LC 36 | — | HRP00052 |
| [Aldastotug](https://patents.google.com/patent/US11739147B2/en) | US11739147B2 | VH 49 + VL 8 | — | A2A5C7E8-3 |
| [Aletekitug](https://patents.google.com/patent/US8637018B2/en) | US8637018B2 | HC 9 + LC 13 / VH 11 + VL 15 / HC 9 + VL 15 / VH 11 + LC 13 | — | H1L2 |
| [Crovalimab](https://patents.google.com/patent/US9765135B2/en) | US9765135B2 | VH 106 + VL 111 + CH 114 | VH 106 + VL 111 | 305LO15-SG115 |
| [Apitegromab](https://patents.google.com/patent/US10751413B2/en) | US10751413B2 | HC 50 + LC 51 / VH 25 + VL 31 / HC 50 + VL 31 / VH 25 + LC 51 | — | Ab2 |
| [Avdoralimab](https://patents.google.com/patent/US8613926B2/en) | US8613926B2 | VH 39 + VL 40 | — | 32F3A6 GL IgG1AEASS / 32F3A6 GL |
| [Axatilimab](https://patents.google.com/patent/US9908939B2/en) | US9908939B2 | HC 27 + LC 19 / VH 23 + VL 15 / HC 27 + VL 15 / VH 23 + LC 19 | — | Ab969.g2 |
| [Benmelstobart](https://patents.google.com/patent/US10435470B2/en) | US10435470B2 | HC 70 + LC 74 / HC 70 + VL 44 | VH 42 + VL 44 / VH 42 + LC 74 | hu5G11-hIgG1 |
| [Bexmarilimab](https://patents.google.com/patent/US11046761B2/en) | US11046761B2 | VH 18 + VL 30 | — | FAR02 VH3/VK5 |
| [Coramitug](https://patents.google.com/patent/US10464999B2/en) | US10464999B2 | HC 82 + LC 86 / VH 65 + VL 76 / HC 82 + VL 76 / VH 65 + LC 86 | — | Hu14G8 H2L3 |
| [Crebankitug](https://patents.google.com/patent/US8298535B2/en) | US8298535B2 | VH 40 + VL 41 | — | C1GM |
| [Denrakibart](https://patents.google.com/patent/US9944697B2/en) | US9944697B2 | HC 67 + LC 68 / HC 67 + VL 62 / VH 46 + LC 68 | VH 46 + VL 62 | C17B302 |
| [Donanemab](https://patents.google.com/patent/US8679498B2/en) | US8679498B2 | HC 15 + LC 14 / VH 12 + VL 11 / HC 15 + VL 11 / VH 12 + LC 14 | — | B12L |
| [Duvakitug](https://patents.google.com/patent/US10138296B2/en) | US10138296B2 | HC 60 + LC 61 / VH 3 + VL 4 / HC 60 + VL 4 / VH 3 + LC 61 | — | 320-587 |
| [Eblasakimab](https://patents.google.com/patent/US7754213B2/en) | US7754213B2 | HC 62 + LC 70 / HC 62 + VL 71 | VH 63 + VL 71 / VH 63 + LC 70 | 10G5-6 IgG4 |
| [Ezabenlimab](https://patents.google.com/patent/US11028169B2/en) | US11028169B2 | HC 33 + LC 34 / VH 23 + VL 24 / HC 33 + VL 24 / VH 23 + LC 34 | — | PD1-3 |
| [Golocdacimab](https://patents.google.com/patent/US10117889B2/en) | US10117889B2 | VH 4 + VL 33 | — | LX5140110 |
| [Varokibart](https://patents.google.com/patent/US11111292B2/en) | US11111292B2 | HC 20 + LC 19 / HC 20 + VL 17 | VH 16 + VL 17 / VH 16 + LC 19 | 3A5.046 |
| [Letaplimab](https://patents.google.com/patent/US11292836B2/en) | US11292836B2 | HC 78 + LC 79 / HC 78 + VL 55 / VH 47 + VL 55 / VH 47 + LC 79 | — | ADI-26630 IgG4 / ADI-26630 |
| [Tagitanlimab](https://patents.google.com/patent/US10465014B2/en) | US10465014B2 | VH 10 + VL 12 | — | 5C10H2L2 |
| [Lusvertikimab](https://patents.google.com/patent/US11098128B2/en) | US11098128B2 | VH 7 + VL 12 | — | N13B2-hVL4 |
| [Marstacimab](https://patents.google.com/patent/US20170073428A1/en) | US20170073428A1 | HC 64 + LC 37 / VH 63 + VL 36 / HC 64 + VL 36 / VH 63 + LC 37 | — | TFPI-106 |
| [Narnatumab](https://patents.google.com/patent/US20090136510A1/en) | US20090136510A1 | VH 6 + VL 8 | — | RON8 |
| [Negalstobart](https://patents.google.com/patent/US11732044B2/en) | US11732044B2 | HC 33 + LC 37 / VH 25 + VL 29 / HC 33 + VL 29 / VH 25 + LC 37 | — | ADI-31853 |
| [Nemolizumab](https://patents.google.com/patent/US8575317B2/en) | US8575317B2 | HC 228 + LC 238 / VH 210 + VL 220 / HC 228 + VL 220 / VH 210 + LC 238 | — | H44L17 / H44-M58/L17 |
| [Plonmarlimab](https://patents.google.com/patent/US10647767B2/en) | US10647767B2 | VH 14 + VL 22 | — | Hu23F4-25 |
| [Revdofilimab](https://patents.google.com/patent/US10040864B2/en) | US10040864B2 | HC 41 + LC 51 / HC 41 + VL 32 / VH 22 + VL 32 / VH 22 + LC 51 | — | Hu3738 |
| [Rulonilimab](https://patents.google.com/patent/US11161904B2/en) | US11161904B2 | VH 19 + VL 20 | — | AB12M4 |
| [Solrikitug](https://patents.google.com/patent/US8637019B2/en) | US8637019B2 | HC 11 + LC 12 / VH 7 + VL 8 / HC 11 + VL 8 / VH 7 + LC 12 | — | Antibody 4 |
