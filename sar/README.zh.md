# SAR Bench

[PatentLSBench](../README.zh.md) · [English](README.md) | **简体中文**

SAR Bench 评价从单篇完整专利 PDF 提取活性数据，以及关联完整小分子代表结构的能力。当前 **V1.0** 不包含 Markush、片段和不定式分子的结构身份评价。联合治疗组的名称和实验上下文完整保留，大分子共同治疗的结构身份不属于当前指标；后续扩展大分子 SAR 与更均衡的数据维度。

[测试数据](data/test.jsonl) · [Hugging Face](https://huggingface.co/datasets/PatSnap/sar-bench) · [评估代码](../evaluation/sar/README.zh.md) · [逐条判据](../evaluation/sar/RUBRIC.zh.md)

## 数据概览

| V1.0 | 数量 |
| --- | ---: |
| 完整专利 PDF | 30 |
| 活性参考记录 | 2,672 |
| 不同参考 InChIKey | 410 |
| 中文 / 英文 PDF | 15 / 15 |

## 数据格式

`data/test.jsonl` 每行一篇专利。`record_id`、`publication_number`、`language` 标识记录；`pdf_path` 相对当前 `sar/` 目录。`pdf_sha256`、`pdf_bytes`、`pdf_page_count` 描述该输入文件；`ground_truth` 是评价参考，不提交给被测系统。

参考的八个内容字段为 `SubstanceCode`（受试实体）、`Indicator`（终点）、`Value`（含比较符、范围和不确定度的文本）、`Unit`、`ExperimentalModel`、`ExperimentalTarget`、`ExperimentalMethod` 及 `structures[].inchikey`。每条活性有稳定 `activity_id`；`names` 保留源名称及位置，`structures[].occurrences` 将每处结构位置绑定到对应分子。列表自身不定义 AND/OR 或穷尽组合组分。

`Activity_position` 是活性证据位置，`structures[].occurrences` 承载结构证据位置。`pageIndex` 是所提供 PDF 从0开始的物理页索引；`bbox` 为左上角原点的归一化 `[x_min,y_min,x_max,y_max]`。活性框通常覆盖表格、段落或图，多条测量可共享来源区域；不等同于单元格定位。名称参考可仅有页码（`bbox:null`）。缺失标量用 `null`、列表用 `[]`；本版分子参考为 InChIKey，不提供 SMILES/MOL 金标文件。

## 使用数据

在仓库根目录执行：

```python
import json
from pathlib import Path

root = Path("sar")
records = [json.loads(line) for line in (root / "data/test.jsonl").read_text().splitlines()]
pdf_input = root / records[0]["pdf_path"]
references = records[0]["ground_truth"]
```

## 任务指令

给被测系统单篇完整 PDF，并要求：

- 提取全部属于当前范围的活性测量；保留不同受试实体、组别、终点、时间点和表格列。
- 将测量关联至原文支持的完整小分子代表结构；保留联合治疗组和共同给药上下文，不将抗体等大分子身份作为当前分子结构目标。
- 保留值的比较符、范围、定性等级和不确定度，以及区分实验所需的体系、靶点和方法信息。
- 结构用完整标准 InChIKey 表示，可同时提供原文支持的异构 SMILES；二者同时给出时须一致；只给出完整结构SMILES时，评价器可派生标准Key，SMILES不单独计为第九字段。不得臆造结构、补全 R 基、默认去盐或补写原文未指定的立体信息。
- 分别提供活性来源与结构来源。活性位置框覆盖对应表格/续表、段落或图；`value_source` 指明实际行列、实验组或时间点。页码按物理 PDF 索引，框为归一化坐标。
- 输出下列严格 JSON。活性文本字段、SMILES和InChIKey为非空字符串或 `null`；页码为整数或 `null`，框为四个数值的数组或 `null`，缺失列表为 `[]`。示例用空值展示载体，实际结果填写原文支持的内容。不要输出 Markdown 围栏、说明文字、重复键、NaN 或 Infinity；不要读取评价参考。

```json
{
  "items": [
    {
      "substance_code": null,
      "indicator": null,
      "value": null,
      "unit": null,
      "experimental_subject": null,
      "experimental_target": null,
      "experimental_method": null,
      "value_source": null,
      "structure": {
        "components": [
          {
            "inchikey": null,
            "smiles": null,
            "pageIndex": null,
            "bbox": null
          }
        ]
      },
      "activity_location": [
        {
          "pageIndex": null,
          "bbox": null
        }
      ]
    }
  ]
}
```

结构候选保留在所属测量中；同一分子的多次出现使用各自的位置，不拼接不同出现的页码和框。没有提取到范围内测量时返回 `{"items":[]}`。

## 评价

八个内容字段、适用字段联合正确性及两类溯源分别报告。参考覆盖、对应关系、细粒度判据和人工裁决要求见[Rubric](../evaluation/sar/RUBRIC.zh.md)，执行入口见[评估说明](../evaluation/sar/README.zh.md)。

## 许可证与免责声明

代码和文档采用 [MIT](../LICENSE)，数据、标注与附件采用 [CC BY-NC 4.0](../LICENSE.data)，第三方材料保留适用权利和条款。材料可能存在错误或遗漏，不构成法律、专利、医疗或监管意见；在依赖这些材料前应审查与验证，见[完整免责声明](../DISCLAIMER.zh.md)。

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
