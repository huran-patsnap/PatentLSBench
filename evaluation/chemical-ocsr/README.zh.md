# Chemical OCSR 评价 V1.0

[数据集](../../chemical-ocsr/README.zh.md) · [English](README.md) | **简体中文**

裁图分子识别、单页 PDF Layout 和 PDF 分子识别分别评价。交付 PDF 仅有一张页面栅格图像、没有文字层，本版不据此证明系统在原生数字 PDF 上的表现。

## 输入与固定目标

图像模式接收一张标注区域裁图，并保留其 `region_id`；PDF 模式接收交付 PDF 字节。`page_no` 为来源专利页码，每个交付 PDF 本身仅有一页，预览仅用于查看。

| 固定范围 | 数量 |
| --- | ---: |
| 页面输入 | 50 |
| Layout 区域，包含非完整化学表达 | 536 |
| 保留的原始 MOL 参考 | 277 |
| 规范 SMILES 目标 | 272 |
| 完整标准 InChIKey 目标 | 272 |

准确成员名单冻结于 [evaluation_masks.json](evaluation_masks.json)。5 条仅有 MOL 的参考不参加相应标识符计分，也不是分子识别负例。模型自行判断的完整性、支持格式或输出有效性不能改变参考范围。

GT 框为左上角原点、范围 `[0,1]` 的 `[x1,y1,x2,y2]`。`coordinate_reference_size` 表示原始标注栅格宽高。按模型自身与交付页面对齐的渲染宽高归一化像素预测，统一处理旋转和可见页几何，不能重复施加 DPI 缩放。

## Layout 对应

每页以 **IoU ≥ 0.5** 建立候选边，做一对一分配：先最大化匹配对数，再最大化总 IoU；仍并列时依 GT `region_id` 和预测稳定序号确定。分子答案不得影响匹配或并列选择。重复、未匹配预测框为 FP，未匹配 GT 区域为 FN。

先固定该 Layout 对应，再对所有分子指标复用；一个预测框无论包含多少分子候选，都仍只有一次 Layout 预测，不能恢复多个 GT 区域。

## 分子身份与计数

在固定名单上比较完整标准 InChIKey。规范 SMILES 精确匹配是使用自身固定名单的独立补充指标，不能临时选择更容易匹配的表示。若从预测 SMILES 或 MOL 派生 Key，须事先声明固定方法并对所有预测一致执行；Key 不能还原 SMILES。

- 每个适用的已匹配区域最多产生 1 个分子 TP。其余所有非空候选均为 FP，包括重复正确答案和无效候选；没有正确候选的目标为 FN。
- 对应到该字段固定名单之外区域的候选，在该分子指标中忽略并报告为未计分；仍评价 Layout。
- 未匹配预测框中的每个非空候选均为 FP。正确标识出现在错误位置不能恢复目标。
- 缺失、空输出和拒识不虚造候选 FP，但未恢复的适用目标仍为 FN。不能丢弃无效候选或先去重。

设 N 为固定目标数，M 为适用匹配区域及未匹配框中的非空候选数，TP 为恢复的目标数，则 `FP=M-TP`、`FN=N-TP`、`P=TP/M`、`R=TP/N`、`F1=2TP/(M+N)`。计数微汇总后计算；M=0 时 P=0。N=0 的诊断分组报告数量和 n/a。未执行的可选指标记为“未评价”；已执行指标中的空输出仍保留在目标分母中。

PDF 目标恢复率 `TP/N` 要求固定 Layout 匹配及分子身份正确，在此配置下等于分子 Recall，不惩罚额外候选，也不是已定义真负例的普通分类准确率。

## 解析与规范化

使用 **RDKit 2024.03.2**。参考和预测 SMILES 均设置 `removeHs=False`、`sanitize=True`、`parseName=False`、`allowCXSMILES=False`；输出设置 `canonical=True`、`isomericSmiles=True`。MOL 解析设置 `sanitize=True`、`removeHs=False`、`strictParsing=True`。标准 InChI 使用 `rdkit.Chem.rdinchi.MolToInchi(mol, '')` 和 `InchiToInchiKey`，要求生成 `InChI=1S/`。

保留组分、形式电荷、同位素、显式氢及指定立体信息，不额外去盐、中和电荷、归一互变异构、宽松解析回退或修补立体。标准 InChI 仍执行固有规范化，因此 Key 一致不证明绘图键序、氢位置或坐标相同。仅连接块或去立体的诊断必须另行命名并分别报告。

原始 MOL 字节保持不变。规范 SMILES 和 Key 是受支持图结构的派生表示，不是重新绘制的结构。标识符为 null 表示未建立安全、受支持的对应表示，不以缩写伪 SMILES 填入标准字段。

## 报告要求

报告数据版本、`region-aligned` 配置、输入模式、工具／解析设置、转换策略、TP/FP/FN、参考覆盖及聚合。图像、PDF Layout 与 PDF 分子分数分别呈现，页面宏平均诊断另行标明。本版提供数据与规范，不提供可执行的 OCSR 识别评分器。

适用数据许可及[完整免责声明](../../DISCLAIMER.zh.md)；文档采用 [MIT](../../LICENSE)。
