# Chemical OCSR

[PatentLSBench](../README.zh.md) · [English](README.md) | **简体中文**

Chemical OCSR 评价化学区域裁图中的分子识别，以及单页专利图像 PDF 中的化学区域定位与识别。**V1.0 数据版本**包含来自50个专利公开号的50页，也可通过 [Hugging Face](https://huggingface.co/datasets/PatSnap/chemical-ocsr-bench/blob/main/README.zh.md) 获取。

## 识别评测范围与计划

当前版本的分子识别评测仅覆盖具有适用参考标识符的完整化学结构；片段与 Markush 主核目前仅参与 Layout 评测。

| 计划上线时间 | 识别评测范围 |
| --- | --- |
| 2026 年 12 月底 | 片段与 Markush 主核 |
| 2027 年 3 月底 | 更完整的 Markush 结构，包含 R 基团具体定义、链接路径及约束关系 |

人工审核的分类标签计划于 2026 年 12 月底上线。

## 数据集概览

| 资源 | 数量 |
| --- | ---: |
| 单页图像 PDF | 50 |
| 化学区域及裁图 | 536 |
| 原始 MOL 参考 | 277 |
| 规范 SMILES／标准 InChIKey 参考 | 各272 |

[`data/test.jsonl`](data/test.jsonl) 一行一页。[`assets/`](assets/) 包含50个PDF、50张预览、536张裁图和277个MOL。PDF仅包含页面栅格图像，没有文字层；预览用于查看。

## 读取数据

从仓库根目录运行。记录中的所有附件路径，包括嵌套参考中的路径，都相对于 `chemical-ocsr/`。

```python
import json
from pathlib import Path

root = Path("chemical-ocsr")
with (root / "data/test.jsonl").open(encoding="utf-8") as file:
    page = json.loads(next(file))

pdf_bytes = (root / page["pdf_path"]).read_bytes()
region = page["layout_gt"][0]
crop_bytes = (root / region["image"]).read_bytes()
print(page["id"], len(pdf_bytes), region["region_id"], len(crop_bytes))
```

整页任务使用PDF字节，图像识别使用裁图字节；`layout_gt` 和 `ocsr_gt` 是评估参考。

Hugging Face 示例固定读取数据版本 `V1.0`，评价规则在本仓库维护。

```python
from datasets import load_dataset

regions = load_dataset(
    "PatSnap/chemical-ocsr-bench", "regions", split="test",
    revision="V1.0",
)
print(regions[0]["id"], regions[0]["region_image"].size)
```

## 数据字段

| 字段 | 内容 |
| --- | --- |
| `id`, `patent_no`, `page_no` | 页面ID、公开号和来源专利中的页码；每个交付PDF本身只有一页 |
| `pdf_path`, `preview_image` | PDF输入与预览路径 |
| `coordinate_reference_size` | 原标注栅格的 `[宽,高]` |
| `layout_count`, `ocsr_count` | 区域数与原始MOL参考数，不能代替标识符计分分母 |
| `layout_gt` | `region_id`、归一化 `bbox` 和裁图 `image` |
| `ocsr_gt` | `region_id`、`molfile`、可空 `smiles` 和 `inchikey`，通过 `region_id` 关联定位参考 |

框为左上角原点、范围 `[0,1]` 的 `[x1,y1,x2,y2]`。预测须按与交付页面对齐的渲染结果归一化。

## 评价

图像识别、PDF Layout 和 PDF 分子识别分别报告。PDF 模式先以 IoU ≥ 0.5 固定一对一 Layout 对应，再比较分子。Layout 覆盖 536 个区域；SMILES 和完整 InChIKey 的固定目标名单各含 272 条。计数、准确名单及分子规范化见[评价规则](../evaluation/chemical-ocsr/README.zh.md)。

## 引用

```bibtex
@dataset{patsnap_chemical_ocsr_2026,
  title   = {Patent Page Chemical Structure Detection and Recognition Benchmark},
  author  = {PatSnap},
  year    = {2026},
  version = {1.0},
  url     = {https://huggingface.co/datasets/PatSnap/chemical-ocsr-bench}
}
```

## 许可证与免责声明

代码和项目文档采用 [MIT 许可证](../LICENSE)。本数据集、标注及配套附件采用 [CC BY-NC 4.0](../LICENSE.data)。第三方材料保留其适用权利和单独条款，并附有[来源声明](../evaluation/chemical-ocsr/normalization/NOTICE.md)。

数据集及相关输出可能存在错误或遗漏，不构成法律、专利、医疗或监管意见，也不构成专业认证。在依赖这些材料前，应进行审查与验证；详见[完整免责声明](../DISCLAIMER.zh.md)。
