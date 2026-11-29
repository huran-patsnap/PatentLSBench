# Chemical OCSR evaluation V1.0

[Dataset](../../chemical-ocsr/README.md) · **English** | [简体中文](README.zh.md)

Evaluate crop-image molecular recognition separately from single-page PDF Layout and molecular recognition. The supplied PDFs contain one page-sized raster image and no text layer; this release does not establish born-digital PDF performance.

## Inputs and fixed targets

Image mode receives one annotated region crop and keeps its `region_id`. PDF mode receives the supplied PDF bytes. `page_no` is the source-patent page number; every supplied PDF itself has one page. Previews support inspection.

| Fixed population | Count |
| --- | ---: |
| Page inputs | 50 |
| Layout regions, including noncomplete chemical expressions | 536 |
| Preserved original MOL references | 277 |
| Canonical-SMILES targets | 272 |
| Full standard-InChIKey targets | 272 |

Exact membership is frozen in [evaluation_masks.json](evaluation_masks.json). The five MOL-only references are unscored for the identifier metrics and are not molecular negatives. A model's completeness assessment, supported formats or prediction validity cannot change these populations.

GT boxes are normalized `[x1,y1,x2,y2]` in `[0,1]` with a top-left origin. `coordinate_reference_size` gives the original annotation-raster width and height. Normalize pixel predictions against the model's own aligned page rendering, applying rotation/visible-page geometry consistently and avoiding double DPI scaling.

## Layout assignment

On each page, allow candidate edges at **IoU ≥ 0.5**. Use a one-to-one assignment that first maximizes matched-pair count and then total IoU. Break any remaining tie by GT `region_id` and stable prediction index. Molecular correctness must not influence matching or tie-breaking. Duplicate/unmatched boxes are FP; unmatched regions are FN.

Fix this Layout assignment before comparing molecules and reuse it for every molecular metric. One predicted box remains one Layout prediction, regardless of its number of molecular candidates.

## Molecular identity and counts

Compare full standard InChIKeys on their fixed list. Canonical-SMILES exact match is a separate supplementary metric on its own fixed list; do not choose whichever representation happens to match. Declare any fixed derivation of predicted Keys from SMILES or MOL before evaluation and apply it uniformly. Keys cannot reconstruct SMILES.

- An eligible matched region yields at most one molecular TP. Every additional nonempty candidate is FP, including repeated correct answers and invalid candidates. A target with no correct candidate is FN.
- Candidates in matched regions outside that field's fixed list are ignored for that molecular metric and reported as unscored; Layout still applies.
- Every nonempty candidate in an unmatched predicted box is FP. A correct identifier at the wrong location does not recover a target.
- Missing, empty or refused output creates no artificial candidate FP, while unrecovered eligible targets remain FN. Do not discard invalid candidates or deduplicate outputs.

Let N be the fixed field targets, M the nonempty candidates in eligible matched regions and unmatched boxes, and TP the recovered region targets. Then `FP=M-TP`, `FN=N-TP`, `P=TP/M`, `R=TP/N` and `F1=2TP/(M+N)`. Micro-aggregate counts; when M=0 use P=0. For diagnostic slices with N=0, report counts and n/a. An optional metric that was not run is “not evaluated”; empty output from a metric that was run remains in its denominator.

PDF target recovery `TP/N` requires the fixed Layout match and correct molecular identity. It equals molecular recall under this profile, does not penalize extra candidates and is not ordinary classification accuracy with defined true negatives.

## Parsing and normalization

Use **RDKit 2024.03.2**. Parse both reference and predicted SMILES with `removeHs=False`, `sanitize=True`, `parseName=False` and `allowCXSMILES=False`; serialize with `canonical=True` and `isomericSmiles=True`. MOL parsing uses `sanitize=True`, `removeHs=False` and `strictParsing=True`. Generate standard InChI with `rdkit.Chem.rdinchi.MolToInchi(mol, '')` and `InchiToInchiKey`, requiring an `InChI=1S/` result.

Preserve components, formal charge, isotopes, explicit hydrogen atoms and specified stereochemistry. Apply no additional salt stripping, charge neutralization, tautomer standardization, permissive sanitization fallback or stereo repair. Standard InChI retains its intrinsic normalization, so Key equality does not establish identical drawn bonds, hydrogen placement or coordinates. Connectivity-only or stereo-removed diagnostics must be explicitly named and reported separately.

Original MOL files are unchanged. Supported canonical SMILES/Keys are derived graph representations, not newly drawn structures. A null identifier means no safe supported representation was established; no shorthand pseudo-SMILES is substituted.

### Supported MOL abbreviations

The [frozen dictionary](normalization/fixed_abbreviations.json) defines 37 exact, case-sensitive labels and their attachment rules; do not guess unknown, composite or ambiguous aliases. Expansion works on a graph copy. A source alias must be a neutral, non-isotopic, nonradical, nonchiral dummy atom with one neighbor and one single attachment bond. Fragment atom 0 is the attachment root.

Preserve original atom order, existing bonds/directions/stereo, atom chiral tags and component count. Remove conformers only from the derived expanded graph because added fragment atoms have no source coordinates. Clear only the artificial fragment-root radical upon attachment; preserve source radicals.

Accept expansion only after strict sanitization, no residual dummy/query/alias graph, preserved source graph invariants, stable canonical-SMILES roundtrip, graph-derived/SMILES-derived standard-Key equality and full agreement with an existing source Key when available. These are reference-construction checks; never use a reference answer to repair a prediction. The mapping's [source notice](normalization/NOTICE.md) and complete third-party license are retained.

## Reporting

Report dataset version, `region-aligned` profile, input mode, toolkit/settings, conversion policy, TP/FP/FN, reference coverage and aggregation. Keep image, PDF Layout and PDF molecular scores separate; identify any page-macro diagnostic. This release supplies the data and specification, without an executable OCSR recognition scorer.

Data licensing and full [disclaimer](../../DISCLAIMER.md) apply; documentation uses [MIT](../../LICENSE).
