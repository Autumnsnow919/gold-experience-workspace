# HLE-Diamond 类小样的记录核对

适用于一题一目录、跑测记录内嵌在 task.json 的 `screening` / `blind_screening` 字段里的题包（MorrowLab 的 HLE-Diamond 小样是这个结构）。`sampleqc stats` 只认 harbor 的 result.json，遇到这种包会报「没找到运行记录」，这时用这里的脚本。

## 用法

    python3 tools/sampleqc_hle/hle_audit.py <解压后的包目录>

只读，不联网，只用标准库。

## 它回答什么

1. 每题每个模型的条数和答对数，末行打印合计，拿来和 README、跑测说明里的汇总表逐格对。
2. 整数题按作答末行的 `Answer:` 重判，和记录里的 `correct` 对账，不一致的逐条打出来。选择题和多答案集合题的判分规则各题不同，脚本只对整数题做这一步，其余靠人看终答。
3. 替换痕迹：人名被换成描述词（如 `Meek` 变成 `compelled-edge`）、换词后留下的重复词（`pairing pairing`）、推理里出现工具或代码执行的痕迹。这些说明记录不是接口原文，需要出题方解释。
4. 清洗扫描：本机路径、IP、密钥、工具名。

## 不做什么

- 不验答案对不对。答案要用独立的方法重算，见 `dsh-superagent-sample-review` 的「先过门禁再 roll」和这次工单的报告。
- 不判断记录真假。条数齐、末行对得上，只能说明记录自洽，说明不了它是一次独立跑出来的：没有时间、参数、请求号时，要让出题方补全部尝试清单。
- 包里没有判分规则和模型裁判时，反例测试做不了，不能拿这个脚本的结果当「判过判分」。

## 已知局限

- 只认 `screening` / `blind_screening` 两个字段名和 `<模型>-with-pics-rollN` / `<模型>-text-rollN` 的键名格式。
- 重复词扫描会误报模型自己的口语（如 `wait wait`），看结果时按上下文区分。
