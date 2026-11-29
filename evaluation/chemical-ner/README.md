# Chemical NER evaluation V1.0

[Dataset](../../chemical-ner/README.md) · **English** | [简体中文](README.zh.md)

The task evaluates independent complete `claim` or `description` sections. Model requests contain only `record_id`, `publication_number`, `language`, `section` and `text`; reference answers remain evaluator-only.

## Matching and reporting

Report entity-recognition and structure-normalization precision, recall and F1 separately. The release provides reference data and evaluation requirements; it does not prescribe a frozen canonical matching profile or supply an executable NER scorer.

For a comparison, fix the matching unit, required fields, overlap or exact-boundary rule, name normalization, deduplication, reference eligibility and aggregation before evaluation. Use identical rules across systems. An entity lacking a usable structure reference remains eligible for applicable entity recognition. Use full supplied InChIKeys for that identity metric; do not silently substitute SMILES-derived Keys.

For the declared unit, count TP, predicted items M and applicable references N: `P=TP/M`, `R=TP/N` and `F1=2TP/(M+N)`. State zero-denominator and failed-request conventions. Micro aggregation sums counts before calculating scores. Present claims and description results separately and identify any combined aggregation.

## Reference coverage

| Reference | Mentions |
| --- | ---: |
| All entity references | 6,334 |
| Nonempty SMILES | 6,066 |
| Nonempty InChIKey | 6,016 |
| Both structure fields empty | 268 |
| SMILES without InChIKey | 50 |

All 6,016 supplied Keys have the 27-character shape; syntax does not prove chemical identity. With RDKit **2024.03.2** and default sanitization, 17 mentions representing eight distinct SMILES do not parse. Among the remaining paired references, 5,919 reproduce the supplied full Key and 80 do not: four produce no standard Key, 19 differ only in the standard/nonstandard flag, 52 differ in the first hash block and five share the first block but differ in the full Key. These conversion categories are not proven annotation-error counts; coordination and representation conventions affect conversion.

State the selected structure field, eligible population, toolkit/settings and unsupported representations. The two supplied structure fields are not interchangeable.

Three claim inputs have empty entity-reference lists. They are not certified chemical-free negatives. Keep those inputs and declare their treatment; reference coverage does not establish exhaustive absence.

## Text and offsets

Offsets are zero-based, half-open Unicode code-point intervals in the original section HTML, including markup. Reference names may contain markup or surrounding whitespace; one nested span pair is present. Removing tags, trimming names or flattening nested mentions changes alignment and requires an explicit policy. `ChemicalCompound` and `compound` denote the same entity category.

Reports identify the input IDs, dataset version, split, evaluated system, matching and normalization rules, applicable reference/prediction counts, aggregation and reference limitations. Mention, distinct-name and structure counts are different units.

Data licensing and full [disclaimer](../../DISCLAIMER.md) apply; documentation uses [MIT](../../LICENSE).
