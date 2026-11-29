# SAR 评价 V1.0

[English](README.md) | **简体中文**

[任务与预测格式](../../sar/README.zh.md#任务指令) · [64条原子判据](RUBRIC.zh.md)

评估器每次处理一篇专利：读取严格 JSON 预测，根据已按来源复核的对应关系固定一对一匹配，再评价字段和溯源；不调用模型。响应格式错误抛出 ValueError；报告时保留失败输入，不静默缩小参考分母。语义复核需要独立验证与裁决，所附行为测试不证明 LLM Judge 准确率。

## 运行

已在 Python 3.11 验证。在仓库根目录执行：

```bash
pip install -r evaluation/sar/requirements.txt
cd evaluation/sar
python -m unittest -v test_evaluate
```

使用同一篇专利的 PDF 和参考。对应、字段复核及证据文件按 [Rubric](RUBRIC.zh.md) 生成，不是提交给被测系统的参考答案。

```python
import json
from pathlib import Path
from evaluate import read_predictions, match_records, score_records

case = json.loads(Path("../../sar/data/test.jsonl").read_text().splitlines()[0])
predictions = read_predictions(
    Path("predictions.json").read_text(),
    page_count=case["pdf_page_count"],
)
references = case["ground_truth"]
evidence = json.loads(Path("evidence.json").read_text())
alignment = match_records(
    predictions, references,
    json.loads(Path("correspondence.json").read_text()),
    evidence,
)
report = score_records(
    predictions, references, alignment,
    json.loads(Path("field_review.json").read_text()),
    evidence,
    page_count=case["pdf_page_count"],
)
print(json.dumps(report, ensure_ascii=False, indent=2))
```

## 结果

公开入口只有 `read_predictions`、`match_records`、`score_records`。化学一致性、字段适用性和计数在评分内部统一处理；无效分子图保留在所属测量中，不会从预测分母消失。

`matched_pairs` 给出判定，`chemical_errors` 给出逐条化学诊断。对应、字段或未匹配预测仍需复核时，状态为 `pending_adjudication`，`metrics` 为 `null`。参考外可能正确的测量不能直接计错；完整位置框未命中已公布参考时也先保留未决；来源明确证实错误可以裁决，正确的另一次出现须补充经核验的参考几何后重新匹配。必要时按来源修订参考或复核，不为得到分数而强行裁决。

裁决完成后，`metrics.fields` 分别报告8个内容和2个溯源字段的 TP/FP/FN、P/R/F1；`metrics.record` 报告全部适用内容字段的联合正确性。双方缺失为不适用，不产生 TP；分母为0的比例返回 `null`，保留计数。跨专利微汇总先累加 TP/FP/FN 再计算比例。它们是字段/记录指标，不是64条判据的加总分。

数据和参考采用 [CC BY-NC 4.0](../../LICENSE.data)，代码和文档采用 [MIT](../../LICENSE)；见[免责声明](../../DISCLAIMER.zh.md)。
