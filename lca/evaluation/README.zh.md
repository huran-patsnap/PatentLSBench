# LCA 评分说明

[English](README.md) | **简体中文**

在仓库根目录运行，使用 Python 3.10 或更高版本和 RDKit（`python -m pip install rdkit`）。

```sh
python lca/evaluation/score.py predictions.jsonl --output scores.json
```

每篇专利提交一行 JSON，`candidates` 是推荐列表。请填写测试集中的完整专利公开号，包括末尾的文献种类代码（本例为 B2）。

```json
{"publication_number":"US9517988B2","candidates":[{"candidate_code":"Compound 16","structure":{"smiles":"C[C@H](C1CC1)C2=CC=CC(=C2O)C(C)C"}}]}
```

化药每个候选填写一个专利内代号。抗体在 `candidate_code` 填写专利内名称，并在同一候选上填写 `sequence_ids` 和 `structure`，均按链或结构域标记。例如，编号可写为 `{"VH":"SEQ ID NO. 12","VL":"SEQ ID NO. 14"}`，结构字段填对应的完整氨基酸序列。按推进优先级从高到低排列 `candidates`。评分取数组前 10 项（Top‑10），不足 10 项时取全部。重复项占用名额，每篇专利在每项指标中最多命中一次。遗漏专利按身份未命中处理；重复提交公开号或使用未知公开号会报错。

## 判定与统计

1. **Hit Rate@10**。化药匹配标注的实施例或化合物代号。抗体匹配 `target.candidate_codes` 中的专利内抗体名称或克隆代号，填写在 `candidate_code`。匹配忽略大小写和多余空白，并作 Unicode NFKC 规范化。
2. **Structure Accuracy**。 依据 `structure` 字段核对身份命中候选的结构。化药通过 RDKit 解析并比对规范化的异构 SMILES，保留立体化学和各独立组分。若专利披露了目标抗体配对的全长重链和全长轻链，须提交 HC 和 LC。仅在专利未披露该目标抗体的全长链对时，提交重链和轻链可变区 VH 和 VL。同一候选须提交该对序列的类型、SEQ ID 和氨基酸序列值，两个类型、两个编号及两条序列均须匹配。忽略氨基酸字母大小写和空白。

按全部专利、化药专利和抗体专利分别统计，每篇在每项指标中最多计一次。

| 指标 | 分子 | 分母 |
|---|---|---|
| Hit Rate@10 | 前 10 个候选中至少有一项匹配人工标注分子专利内标识的专利篇数 | 该组全部测试专利篇数 |
| Structure Accuracy | 至少有一个候选同时满足身份命中和结构正确的专利篇数 | 该组身份命中的专利篇数 |

脚本输出字段依次为 `identity_hit_rate` 和 `structure_sequence_hit_rate`。

例如，60 篇中有 40 篇命中身份，其中 20 篇在同一候选上给对了结构或一对标注序列，两项分别为 40/60（66.7%）和 20/40（50%）。分母为零时输出 `null`。
