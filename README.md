<p align="center">
  <img src="assets/brand-logos.svg" alt="PatentLSBench and PatSnap" width="704">
</p>

<h1 align="center">PatentLSBench</h1>

**English** | [简体中文](README.zh.md)

**A Patent-Grounded Benchmark for Life Science Models and Agents**

PatentLSBench evaluates large language models and AI agents on life-science tasks grounded in patent evidence.

[GitHub](https://github.com/patsnap/PatentLSBench) | [🤗 Chemical NER](https://huggingface.co/datasets/PatSnap/chemical-ner-bench) | [🤗 Chemical OCSR](https://huggingface.co/datasets/PatSnap/chemical-ocsr-bench) | [🤗 SAR](https://huggingface.co/datasets/PatSnap/sar-bench)

## Evaluation tasks

| Task | Input | Output | Release and resources |
| --- | --- | --- | --- |
| [Chemical NER](chemical-ner/README.md) | Patent claims or description text | Chemical entities and associated molecular structures | Released · [Test data](chemical-ner/data/test.jsonl) |
| [Chemical OCSR](chemical-ocsr/README.md) | Chemical structure image or single-page PDF | Molecular structures; PDF mode also includes chemical-region boxes | Released · [Test data](chemical-ocsr/data/test.jsonl) |
| [LCA](lca/) | One complete composition-of-matter patent PDF | Ranked candidate molecules with patent identifiers and corresponding structures or sequences | Released · [Test data](lca/data/test.jsonl) · [Scoring](lca/evaluation/README.md) |
| [SAR](sar/README.md) | Single complete patent PDF | Activity measurements linked to representative complete small-molecule structures and separate evidence locations | Released · [Test data](sar/data/test.jsonl) |
| [LS Research](ls-research/) | Research question | Answer or report with source citations | Planned: end of December 2026 |

## Datasets

Chemical NER, Chemical OCSR and SAR provide datasets on GitHub and Hugging Face, with the same core records, references and source assets. Hugging Face also provides Parquet views, with each dataset maintained in a separate repository.

- **Chemical NER V1.0:** 11 patent publications, 22 complete claim or description inputs and 6,334 entity reference mentions, covering Chinese, English, Japanese and Korean.
- **Chemical OCSR V1.0:** 50 single-page raster PDFs, 536 annotated chemical regions, 277 MOL references and 272 paired SMILES/InChIKey references.
- **SAR V1.0:** 30 complete patent PDFs, 2,672 activity-reference records and 410 distinct reference InChIKeys, with 15 Chinese and 15 English PDFs.
- **LCA V1.0:** 60 composition-of-matter patents, covering 30 chemical drugs and 30 antibodies.

Molecular recognition evaluation in the current OCSR release is limited to complete chemical structures with applicable reference identifiers. Layout evaluation also covers noncomplete structures.

## Evaluation

[Chemical NER](evaluation/chemical-ner/README.md) · [Chemical OCSR](evaluation/chemical-ocsr/README.md) · [SAR](evaluation/sar/README.md) · [LCA](lca/evaluation/README.md)

GitHub maintains task instructions, evaluation rules and necessary code. Hugging Face provides datasets and attachments.

Reports identify the evaluated system, dataset/reference revision, matching or rubric criteria, counting units, reference coverage and adjudication of unresolved cases. Compare models or agents using consistent task materials, evidence scope, information cutoff, permitted tools and execution budgets. Report each task separately; PatentLSBench defines no cross-task overall score.

## Planned releases

| Planned date | Release |
| --- | --- |
| End of December 2026 | Open-source release of the LS Research dataset |
| End of December 2026 | Publication of a technical report or paper |
| End of December 2026 | OCSR recognition evaluation for fragments and Markush cores |
| End of December 2026 | Release of manually reviewed OCSR classification labels |
| End of March 2027 | OCSR evaluation for more complete Markush structure recognition, including explicit R-group definitions, linkage paths and constraints |

## Capability expansion

The current SAR release covers complete-structure small-molecule SAR. Future releases will extend to macromolecular SAR and more balanced dataset dimensions.

PatentLSBench will expand to integrated chemical-information workflows, sequence and modification profiling, macromolecule sequence–activity evidence, competitive landscape and asset comparison, and agent execution behavior.

## Citation

```bibtex
@misc{patsnap_patentlsbench_2026,
  title  = {PatentLSBench},
  author = {PatSnap},
  year   = {2026},
  url    = {https://github.com/patsnap/PatentLSBench}
}
```

## License and Disclaimer

Code and project documentation are licensed under the [MIT License](LICENSE). Datasets, annotations and accompanying assets are released under [CC BY-NC 4.0](LICENSE.data).

PatentLSBench materials and related outputs may contain errors or omissions and do not constitute legal, patent, medical or regulatory advice or professional certification. Users must review and validate them before relying on them, ensure they have the necessary rights to process materials, and comply with applicable licenses and access terms; see the [full disclaimer](DISCLAIMER.md).

Copyright (c) 2026 PatSnap.
