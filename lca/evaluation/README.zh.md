# LCA 评分说明

[English](README.md) | **简体中文**

在仓库根目录运行，使用 Python 3.10 或更高版本和 RDKit（`python -m pip install rdkit`）。

```sh
python lca/evaluation/score.py predictions.jsonl --output scores.json
```

每篇专利提交一行 JSON，`candidates` 是推荐列表。将下面的示例公开号替换为测试集中的公开号。

```json
{"publication_number":"EXAMPLE","candidates":[{"candidate_code":"Compound 7","structure":{"smiles":"CCO"},"rationale":"推荐依据及 PDF 页码"}]}
```

小分子每个候选填写一个专利内代号。抗体在同一候选上填写 `sequence_ids` 和 `structure`，均按链或结构域标记。例如，编号可写为 `{"VH":"SEQ ID NO. 12","VL":"SEQ ID NO. 14"}`，结构字段填对应的完整氨基酸序列。按推进优先级从高到低排列 `candidates`。评分取数组前 10 项（Top‑10），不足 10 项时取全部。重复项占用名额，每篇专利在每项指标中最多命中一次。遗漏专利按身份未命中处理；重复提交公开号或使用未知公开号会报错。

## 判定与统计

1. **身份。** 小分子匹配任一标注的实施例或化合物代号，忽略大小写和多余空白，并作 Unicode NFKC 规范化。抗体要求每个已标注的链或结构域都匹配正确的 SEQ ID。类型键区分大小写，编号支持整数或字符串。可以提供抗体名称，仅有名称不足以命中。
2. **结构或序列。** 在身份命中的候选上，小分子通过 RDKit 解析并比对规范化的异构 SMILES，保留立体化学和各独立组分。抗体忽略序列中的大小写和空白，每个标注类型都须逐位一致。未标注的额外类型不参与评分。身份与正确的结构或序列须出自同一候选。

按全体、小分子、抗体分别统计两个指标。`identity_hit_rate` 的分母是该组测试专利总数，分子是身份命中篇数。`structure_sequence_hit_rate` 的分母是身份命中篇数，分子是其中结构或全部标注序列均正确的篇数。分母为零时，命中率输出 `null`。
