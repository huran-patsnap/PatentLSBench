# SAR Bench

[PatentLSBench](../README.zh.md) · [English](README.md) | **简体中文**

SAR Bench 评测从**单篇完整专利 PDF** 中提取活性数据，并关联各组活性数据对应的代表性分子结构的能力。**V1.0 覆盖具有完整分子结构的小分子 SAR。** Markush 结构、含未确定变量的结构及片段不在本版分子评测范围内。

[测试数据](data/test.jsonl) · [Hugging Face](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/README.zh.md) · [任务指令](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/task_instruction.zh.txt) · [预测格式](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/prediction_schema.json) · [评价规则](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/README.zh.md)

## 数据集概览

| 项目 | V1.0 |
| --- | ---: |
| 专利 PDF 输入 | 30 |
| 活性参考记录 | 2,672 |
| 不同参考 InChIKey | 410 |
| 中文 / 英文 PDF | 15 / 15 |

PDF 涵盖 AU、CA、CN、EP、US 与 WO 公开号。每篇 PDF 为独立输入；同一分子结构可以关联多组测量，因此活性记录数与不同结构数不同。

## 数据格式

[`data/test.jsonl`](data/test.jsonl) 每行是一篇专利的记录。`record_id` 标识记录；`publication_number` 为专利公开号；`language` 为 `zh` 或 `en`。`pdf_path` 相对于本 `sar/` 目录；`pdf_sha256`、`pdf_bytes` 和 `pdf_page_count` 描述对应的实际输入文件。`ground_truth` 包含该篇的活性参考记录。

主评价包含八个内容字段：

| 字段 | 含义 |
| --- | --- |
| `SubstanceCode` | 受试化合物或物质代号 |
| `Indicator` | 活性指标或实验终点 |
| `Value` | 文本形式的结果，保留比较符、范围及不确定性 |
| `Unit` | 测量单位 |
| `ExperimentalModel` | 实验体系、细胞系、生物体或受试对象 |
| `ExperimentalTarget` | 分子或生物学靶标 |
| `ExperimentalMethod` | 活性测定或测量方法 |
| `structures[].inchikey` | 所关联代表性分子结构的完整标准 InChIKey |

每条活性记录有独立的 `activity_id`。`names` 包含来源名称别名及已提供的名称位置。每个关联结构包含其 `SubstanceCode`、`inchikey` 和 `occurrences`；每处结构出处均保留自己的 `pageIndex`、`bbox` 与名称。重复出处是同一结构的备选证据，不增加活性测量数。联合用药或共同治疗实验需完整保留实验组及共同治疗的文本上下文。化学身份指标仅评价已提供参考的完整小分子代表性结构；抗体等大分子共同治疗的结构身份不在当前指标范围。结构数组本身不定义 AND/OR 关系。

`Activity_position` 表示活性证据位置；`structures[].occurrences` 承载与分子身份绑定的 **Structure_position**。两类位置独立于主八字段评价。`pageIndex` 为分发 PDF 从 0 开始的物理页序号；`bbox` 为以左上角为原点、归一化到 `[0,1]` 的 `[x_min, y_min, x_max, y_max]`。`bbox: null` 的页级名称出处不作为几何框。

活性参考框通常覆盖整表、段落或图区域，多条测量可以共用同一框。几何溯源衡量该来源区域的定位，不代表精确单元格或行列准确性。评价时应采用可比的来源区域框，并通过语义证据与 `value_source` 区分具体测量。

缺失标量参考使用 `null`，缺失列表使用 `[]`。本版提供 InChIKey 分子参考，不提供 SMILES 或 MOL 参考文件。

## 使用数据

在仓库根目录运行：

```python
import json
from pathlib import Path

root = Path("sar")
with (root / "data/test.jsonl").open(encoding="utf-8") as stream:
    records = [json.loads(line) for line in stream if line.strip()]
pdf_input = root / records[0]["pdf_path"]
references = records[0]["ground_truth"]
```

向被测系统提供完整 PDF 与[任务指令](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/task_instruction.zh.txt)，将 `ground_truth` 与模型请求隔离。[预测 Schema 与示例](https://huggingface.co/datasets/PatSnap/sar-bench/tree/main/evaluation) 定义严格 JSON 输出，包括活性字段、结构身份及独立来源位置。可提交 SMILES 以生成 InChIKey；SMILES 不作为第九个内容评价字段。

## 评价与参考覆盖

在每篇专利内对测量记录进行一对一匹配，各字段沿用同一对应关系。分别报告八个内容字段的精确率、召回率和 F1，以及按适用内容字段计算的联合记录正确性；明确各字段适用的参考与预测分母，每条参考记录不一定具备全部八项金标。双方均缺失的字段不计字段真阳性。活性溯源与结构溯源另行报告。分子身份使用完整标准 InChIKey；几何溯源要求同一物理页且 **IoU > 0.7**，语义来源一致不能替代几何准确性。适用范围、单位换算、联用及聚合规则见[字段规则与评价协议](https://huggingface.co/datasets/PatSnap/sar-bench/blob/main/evaluation/README.zh.md)。

所提供参考定义本版评价覆盖，**并非每篇 PDF 中全部测量的穷尽人工核验清单**。对未匹配预测，应核对原始 PDF，区分错误与超出参考覆盖的正确测量；参考缺失不代表没有活性。报告未决项及其裁决情况；缺少参考字段也不自动意味着有原文支持的预测错误。

语义规则与参考 Judge 提示词用于支持可复现的审查。自动语义判定需独立验证，并对不确定项进行人工裁决；提供提示词不等于已获得经过验证的自动准确率。仅在规则、参考版本与裁决政策一致时比较系统结果。

## 后续覆盖

后续将扩展**大分子 SAR**，并提供维度分布更均衡的数据。

## 许可证与免责声明

代码和项目文档采用 [MIT 许可证](../LICENSE)。数据集、标注及配套附件采用 [CC BY-NC 4.0](../LICENSE.data)。第三方材料仍受其适用权利和单独条款约束。

数据集及相关输出可能存在错误或遗漏，不构成法律、专利、医疗或监管意见，也不构成专业认证。使用前应进行审查与验证；详见[完整免责声明](../DISCLAIMER.zh.md)。

## 引用

```bibtex
@dataset{patsnap_sar_bench_2026,
  title   = {SAR Bench},
  author  = {{PatSnap}},
  year    = {2026},
  version = {1.0},
  url     = {https://huggingface.co/datasets/PatSnap/sar-bench}
}
```
