# 各家客户的验收口径（截至 2026-11-25 群里和文档里出现过的）

客户的口径会变。拿到小样先问清（或从交办消息、包里 README 看出）给谁、按哪份要求；下面只是已知的，用之前核对最新的群消息和文档。客户名只在内部质检报告里写，不写进对外的小样文件。

## 各家偏重（苏苏 11-14）

- 小米：区分度。会给一个门禁，告诉你百分之多少没过、为什么没过，但不说细节（怕被 hack）；质量超过标准才采买。一开口就要 50 个小样。
- 阿里：难度。
- 字节：真实性。最反感「一看就是 AI 生成」的题。
- Kimi：很少外采，内部造题很自信；会小批量买自己做不了的（比如硬件），当种子学。
- 国内采购权力大，研究员有质量话语权；国外完全研究员驱动。

## 腾讯混元（TB4 / TB-Science 小样，2026-11-17 至 11-19 交付）

- D1：混元 HY4 跑 8 次，通过率 ≤ 0.4。
- D2：SOTA（GPT-6 Astra）跑 5 次，通过率 ≤ 0.8。
- 成功轨迹平均轮次 > 80，只算主会话。
- 要求人工 + LLM 双重质检，有人工签核。
- 混元自己的 rollout 不能出现在给别家的包里（11-17 去掉了 HY4 rollout 再给阿里）。
- 已交付过其他客户的题不能再给（11-17 换题）。

## TB4 新项目（2026-11-06 Jiaqi 发的官方验收要求）

- D01 单题难度：GPT-6 Astra、Opus 5.5、Qwen3.8-max-0902 各跑 4 次，各自 avg@4 ≤ 0.5（每个模型 4 次最多成功 2 次）。模型配置、预算、公开成功条件测试前固定；不强制要求 frontier 能解出，oracle 合理即可。
- D03 交互轮次：整个数据集在 frontier 模型上的轮次 p10 > 60。
- 简化版：Astra / Opus 5.5 二选一，推理开 Max，harness 用 mini-swe-agent，跑 3 次过 2 次或以内；成功轨迹步数 > 50；最好至少有一条成功轨迹（Astra 全 0 就补一条 Opus 的成功）。
- 采购需求全文：reference/customer-tb4-procurement.md；甲方两轮反馈的整改核查清单：reference/customer-tb4-feedback-checklist.md。
- 甲方要求难度来自领域专业知识，不能刻意拉长轨迹、人为增加复杂度；题目贴近真实场景。

## TB-Science（外发版要求）

- 用 Codex + GPT-5.6 Sol (max) 或 Claude Code + Opus 5 评测。四档：Frontier ≤ 20%（占 20–25%）、Advanced Plus 20–35%（35–40%）、Advanced 35–50%（30–35%）、Core 50–60%（5–10%）；约 90% 的题平均通过率 ≤ 50%（≤ 2/4）。
- 成功轨迹 agent turns ≥ 60。
- 目录结构：instruction.md、task.toml、environment/、solution/（solve.sh、reference_solution.md、solution_explanation.md）、tests/（test.sh、verifier、fixtures）。全文：reference/customer-tbs-delivery-requirements.md。
- 单个类别不超过 30%（11-17 包的已知限制里写过）。

## ALE（腾讯、阿里都在要，2026-11-02）

- 每个最终版本用 GPT-6.1-Sol 或 Opus-5.5、reasoning effort = max，跑 8 次独立有效尝试，只保留成功 1–3 次的题（通过率 12.5% / 25% / 37.5%）；成功 0 次或 4–8 次都不合格。
- 每题先在正式环境验证参考基线，再测空提交 / no-op、错误反例、正确替代答案；每条申报成功的轨迹做防 hack 审核；token 和轮数可复算；系统反例质检。
- 要求有真实授权与可追溯的领域审核证据；但小样阶段 Jiaqi 定的是只看质量、难度、契合度，授权材料不作为小样扣分项（11-02），报告里如实列出缺什么。
- 需求文档全文：reference/customer-ale-spec.md。

## 混元公众号需求（2026-11-17 嘉文转的链接）

- 链接在群「小样优化 E 神指导」11-17 12:30 的话题里。需要时打开看，以原文为准。
