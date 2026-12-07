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

1. **身份。** 小分子匹配任一标注的实施例或化合物代号，忽略大小写和多余空白，并作 Unicode NFKC 规范化。抗体匹配下表中任意一组角色及其 SEQ ID；指定组合还需填写该行的克隆代号。
2. **结构或序列。** 在身份命中的候选上，小分子通过 RDKit 解析并比对规范化的异构 SMILES，保留立体化学和各独立组分。在同一个候选内，命中组合的每条序列，以及额外提交的已标注角色的序列，都须按角色逐位正确。忽略氨基酸字母大小写和空白。

按全部专利、小分子专利和抗体专利分别统计，每篇在每项指标中最多计一次。

| 指标 | 分子 | 分母 |
|---|---|---|
| 身份 Hit rate（`identity_hit_rate`） | 前 10 个候选中至少有一个身份命中的专利篇数 | 该组全部测试专利篇数 |
| 结构或序列 Hit rate（`structure_sequence_hit_rate`） | 至少有一个候选同时满足身份命中和结构或序列提取正确的专利篇数 | 该组身份命中的专利篇数 |

例如，60 篇中有 40 篇命中身份，其中 20 篇在同一候选上给对了结构或完整序列组合，两项分别为 40/60（66.7%）和 20/40（50%）。分母为零时输出 `null`。

## 30 篇抗体的判定规则

评分脚本自动读取同目录下的 [antibody_rules.json](antibody_rules.json)，按专利公开号查找规则，并与主 JSONL 中该药物的序列编号和序列值核对。

- `without_clone` 列出仅凭编号即可确定目标抗体的组合。任选一组，在同一候选中给全序列类型及对应编号即可命中身份。若填写了 `candidate_code`，代号也须与目标一致。
- `with_clone` 列出的组合由不同抗体版本共用，仅凭这组编号会同时匹配多个版本。使用这类组合时，还须在同一候选的 `candidate_code` 中填写该篇 `required_codes` 所列的一个代号。30 篇中有 5 篇涉及此要求，共 8 个组合。
- 例如，Denrakibart 的 VH 46 + VL 62 需要同时给出 `C17B302`。若给出 VH 46 + LC 68，这组编号已经能确定目标抗体，可以省略代号。

下表中，斜线分隔可选组合，加号连接同一候选须同时给出的编号。额外提交的已标注序列类型也要核对编号。若该篇列有 `excluded_ids`，提交其中明确排除的编号会使身份判定失败。

| 药物 | 专利 | 无需克隆代号 | 另需克隆代号 | 克隆代号 |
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
