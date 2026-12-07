# LCA benchmark

[PatentLSBench](../README.zh.md) · [English](README.md) | **简体中文**

从专利披露的数百个分子中甄别出少数真正值得推进的关键化合物，是先导化合物发现的起点，也是早期药物发现中一项常规且关键的工作。相比期刊论文，专利更早披露未发表的构效关系数据；长期以来，药物化学家依靠经验与化学信息学启发式规则完成这一甄别。当前，一些 Agent 已能自动完成先导化合物分析并输出候选分子名单 —— 但 "能给出名单" 不等于 "给对了名单"：所选分子是否真正具备活性与开发潜力，至今仍缺乏可核验的衡量手段。本基准正是为填补这一缺口而建：**直接度量 Agent 能否找到真正值得推进的分子。**

本基准验证 Agent 能否完成这样一项专利分析：给定一篇核心物质专利，它能否基于专利中已披露的实验结果与结构信息，推荐出值得跟进的分子，并准确给出这些分子在专利中的身份代号及对应结构或序列？

我们采用**回顾式验证**：以后来真正推进成药的分子为标准答案，为每个药物回溯其早期核心物质专利，并标注该药物在核心物质专利中的化合物代号或者抗体名称，以及在该专利中对应的结构或序列。测试时，仅向 Agent 提供这篇专利，考察它能否依据当时专利中公开的线索，将目标分子列入值得推荐分子名单。并准确识别目标分子在专利中披露的结构或序列。

[测试数据](data/test.jsonl) · [评分说明](evaluation/README.zh.md)

## 数据集概览

| 项目 | V1.0 |
| --- | --- |
| 核心物质专利 / 已知推进目标 | 60 / 60 |
| 药物类型 | 小分子化药 / 单克隆抗体 |
| 各类型药物数 | 30 / 30 |
| PDF 页数 | 27–1,418 |

## 数据字段

所有字段保存在 `data/test.jsonl` 中，每行对应一篇专利。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `publication_number` | string | 专利公开号 |
| `patent_pdf_path` | string | 专利PDF路径 |
| `patent_pdf_pages` | integer | 随附 PDF 的页数 |
| `pdf_sha256` | string | PDF 文件的 SHA-256 校验值 |
| `drug_name_and_codes` | list[string] | 药物名称或药物代号 |
| `molecule_type` | string | 小分子 `small_molecule` 或抗体 `antibody` |
| `patent_entity_count` | integer | 小分子专利中的化合物总数，或抗体专利中的序列总数 |
| `identity.candidate_codes` | list[string] | 目标分子在专利中的身份标识，如实施例名称或化合物代号 |
| `identity.sequence_ids` | object | 单克隆抗体药物的序列类型及其在专利中的序列编号（SEQ ID） |
| `structure` | object | 小分子的异构 SMILES 和 Standard InChIKey；单克隆抗体药物的序列类型及对应的氨基酸序列。HC/LC 为完整重链/轻链，VH/VL 为重链/轻链可变区，CH/CL 为重链/轻链恒定区。 |
| `evidence_path` | string | 目标结构在专利中的结构或序列定位图 |
| `evidence_sha256` | string | 证据图片的 SHA-256 校验值 |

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

## 评价与参考范围

每篇专利按推荐优先级从高到低取前 10 个候选（Top‑10），少于 10 个时取全部，统计两个 Hit rate。

- **身份 Hit rate**：推荐列表包含目标药物专利内身份的篇数 ÷ 测试专利总数。小分子匹配实施例名称或化合物代号；抗体须匹配一组按篇核准的序列类型与 SEQ ID，共用组合还须匹配规定的克隆代号。
- **结构或序列 Hit rate**：身份命中且该候选结构或序列正确的篇数 ÷ 身份命中的篇数。小分子比对规范化的异构 SMILES；抗体按命中组合逐条比对，额外提交的已标注序列也须正确。

[评分规则与运行命令](evaluation/README.zh.md)

## 许可证与免责声明

代码和项目文档采用 [MIT 许可证](../LICENSE)。数据、标注及配套附件采用 [CC BY-NC 4.0](../LICENSE.data)。使用前请核验数据及相关输出，并参阅[完整免责声明](../DISCLAIMER.zh.md)。

## 引用

```bibtex
@dataset{patsnap_lca_benchmark_2026,
  title   = {LCA benchmark},
  author  = {PatSnap},
  year    = {2026},
  version = {1.0},
  url     = {https://github.com/patsnap/PatentLSBench/tree/main/lca}
}
```
