# LCA-bench

[PatentLSBench](../README.zh.md) · [English](README.md) | **简体中文**

LCA-bench 用来评估 AI Agent 能否从专利披露的分子中筛选出值得跟进的候选。测试集共收录 60 篇专利，其中化药与抗体各 30 篇。我们以每篇专利中后续研发实际推进的分子为标注对象，记录其专利内标识及对应的化学结构或抗体序列，作为评测的标准答案。评测时仅向 AI Agent 提供专利原文，考察其能否根据当时公开的专利证据，将后续实际推进的分子列入候选名单，并准确还原专利中披露的分子结构。

[测试数据](data/test.jsonl) · [评分说明](evaluation/README.zh.md)

## 数据集概览

| 项目 | 内容 |
| --- | --- |
| 核心物质专利 | 60 篇 |
| 药物类型 | 化药30篇，抗体30篇 |
| 平均每篇化药专利中包含的化合物数量 | 1,530.8 个 |
| 平均每篇抗体专利中包含的序列数量 | 84.2 个 |
| 数据许可 | [CC BY-NC 4.0](../LICENSE.data) |

## 数据字段

所有字段保存在 `data/test.jsonl` 中，每行对应一篇专利。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `publication_number` | string | 专利公开号 |
| `patent_pdf_path` | string | 专利PDF路径 |
| `patent_pdf_pages` | integer | PDF 页数 |
| `drug_name_and_codes` | list[string] | 标注分子的药物名称或研发代号 |
| `molecule_type` | string | 标注分子的类型，化药或抗体 |
| `patent_entity_count` | integer | 化药专利中的化合物总数，或抗体专利中的序列总数 |
| `target.candidate_codes` | list[string] | 标注分子在本篇专利中的标识，如实施例编号、化合物代号或抗体名称 |
| `target.sequence_ids` | object | 标注分子在本篇专利中的序列类型及对应的序列编号（SEQ ID） |
| `structure` | object | 化药的异构 SMILES 和 Standard InChIKey；抗体药物的序列类型及对应的氨基酸序列。若专利披露了目标抗体配对的全长重链和全长轻链，须提交 HC 和 LC。仅在专利未披露该目标抗体的全长链对时，提交重链和轻链可变区 VH 和 VL。 |
| `evidence_path` | string | 标注分子的结构在专利中的定位图 |

## 快速读取

```python
import json
from pathlib import Path

root = Path("lca")
with (root / "data/test.jsonl").open(encoding="utf-8") as stream:
    tasks = [json.loads(line) for line in stream if line.strip()]
pdf = root / tasks[0]["patent_pdf_path"]
print(len(tasks), pdf.is_file())  # 60 True
```

## 评测指标

| 指标 | 指标含义 |
| --- | --- |
| Hit Rate@10 | 前 10 个候选中包含人工标注分子的专利占比。化药按专利内实施例或化合物代号命中，抗体按专利内抗体名称或克隆代号命中。 |
| Structure Accuracy | 人工标注分子结构识别的准确性，化药核对 `structure` 中的结构；抗体同时核对序列类型、`target.sequence_ids` 中的编号和 `structure` 中的序列值。 |

[评分说明](evaluation/README.zh.md)

## 许可证与免责声明

代码和项目文档采用 [MIT 许可证](../LICENSE)。数据、标注及配套附件采用 [CC BY-NC 4.0](../LICENSE.data)。使用前请核验数据及相关输出，并参阅[完整免责声明](../DISCLAIMER.zh.md)。

## 引用

```bibtex
@dataset{patsnap_lca_bench_2026,
  title   = {LCA-bench},
  author  = {PatSnap},
  year    = {2026},
  version = {1.0},
  url     = {https://github.com/patsnap/PatentLSBench/tree/main/lca}
}
```
