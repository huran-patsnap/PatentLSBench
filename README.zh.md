<p align="center">
  <img src="assets/brand-logos.svg" alt="PatentLSBench and PatSnap" width="704">
</p>

<h1 align="center">PatentLSBench</h1>

[English](README.md) | **简体中文**

**基于专利证据的生命科学模型与 Agent 评测基准**

PatentLSBench 以专利证据为基础，评测大语言模型与 AI Agent 的生命科学专业任务能力。

[GitHub](https://github.com/patsnap/PatentLSBench/blob/main/README.zh.md) | [🤗 Chemical NER](https://huggingface.co/datasets/PatSnap/chemical-ner-bench/blob/main/README.zh.md) | [🤗 Chemical OCSR](https://huggingface.co/datasets/PatSnap/chemical-ocsr-bench/blob/main/README.zh.md) | [🤗 SAR](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/README.zh.md)

## 评测任务

| 任务 | 输入 | 交付 | 发布与资源 |
| --- | --- | --- | --- |
| [Chemical NER](chemical-ner/README.zh.md) | 专利权利要求或说明书文本 | 化学实体及关联分子结构 | 已发布 · [测试数据](chemical-ner/data/test.jsonl) |
| [Chemical OCSR](chemical-ocsr/README.zh.md) | 化学结构图像或单页 PDF | 分子结构；PDF 模式另含化学结构区域框 | 已发布 · [测试数据](chemical-ocsr/data/test.jsonl) |
| [LCA](lca/README.zh.md) | 一篇完整的核心物质专利 PDF | 按优先级排列的候选分子、专利内标识及对应结构或序列 | 已发布 · [测试数据](lca/data/test.jsonl) · [评分说明](lca/evaluation/README.zh.md) |
| [SAR](sar/README.zh.md) | 单篇完整专利 PDF | 关联代表性完整小分子结构及独立证据位置的活性测量 | 已发布 · [测试数据](sar/data/test.jsonl) |
| [LS Research](ls-research/) | 研究问题 | 完整回答或报告及来源引用 | 计划于 2026 年 12 月底开源 |

## 数据集

Chemical NER、Chemical OCSR 与 SAR 在 GitHub 和 Hugging Face 均提供数据，核心记录、参考答案与源附件一致；Hugging Face 另提供 Parquet 视图，各数据集使用独立仓库维护。

- **Chemical NER V1.0**： 11 个专利公开号、22 条完整权利要求或说明书输入、6,334 处实体参考提及，涵盖中文、英文、日文和韩文。
- **Chemical OCSR V1.0**： 50 个单页栅格 PDF、536 个已标注化学区域、277 个 MOL 参考，以及 272 对 SMILES/InChIKey 参考。
- **SAR V1.0**：30 篇完整专利 PDF、2,672 条活性参考记录和 410 个不同参考 InChIKey，包含 15 篇中文与 15 篇英文 PDF。
- **LCA V1.0**：60 篇核心物质专利，化药与抗体各 30 篇。

当前 OCSR 的分子识别评测仅覆盖具有适用参考标识符的完整化学结构；Layout 评测同时覆盖非完整结构。

## 评价

[Chemical NER](evaluation/chemical-ner/README.zh.md) · [Chemical OCSR](evaluation/chemical-ocsr/README.zh.md) · [SAR](evaluation/sar/README.zh.md) · [LCA](lca/evaluation/README.zh.md)

任务指令、评价规则和必要代码在 GitHub 统一维护；Hugging Face 提供数据集及附件。

报告注明被测系统、数据与参考版本、匹配或 Rubric 口径、计数单位、参考覆盖和未决裁决。模型或 Agent 在相同任务材料、证据范围、信息截止时间、工具权限和执行预算下比较。各任务分别报告，不合成跨任务总分。

## 发布计划

| 计划时间 | 发布内容 |
| --- | --- |
| 2026 年 12 月底 | 开源 LS Research 数据集 |
| 2026 年 12 月底 | 公布技术报告或论文 |
| 2026 年 12 月底 | 上线片段与 Markush 主核的 OCSR 识别评测 |
| 2026 年 12 月底 | 上线 OCSR 人工审核的分类标签 |
| 2027 年 3 月底 | 上线更完整的 Markush 结构识别评测，包含 R 基团具体定义、链接路径及约束关系 |

## 能力扩展

当前 SAR 覆盖具有完整分子结构的小分子任务，后续将扩展大分子 SAR，并提供维度分布更均衡的数据。

PatentLSBench 将持续扩展化学信息联合交付、序列与修饰档案、大分子序列—活性证据整理、竞争格局与资产对标，并逐步纳入 Agent 执行行为评价。

## 引用

```bibtex
@misc{patsnap_patentlsbench_2026,
  title  = {PatentLSBench},
  author = {PatSnap},
  year   = {2026},
  url    = {https://github.com/patsnap/PatentLSBench}
}
```

## 许可证与免责声明

代码和项目文档采用 [MIT 许可证](LICENSE)。数据集、标注及配套附件采用 [CC BY-NC 4.0](LICENSE.data)。

PatentLSBench 材料及相关输出可能存在错误或遗漏，不构成法律、专利、医疗或监管意见，也不构成专业认证。使用者在依赖这些材料前须进行审查与验证，确保具备处理材料所需的权利，并遵守适用的许可证及访问条款；详见[完整免责声明](DISCLAIMER.zh.md)。

Copyright (c) 2026 PatSnap.
