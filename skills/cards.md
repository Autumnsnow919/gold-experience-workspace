适用于要用卡片呈现一组结构化信息时：有人要「项目卡片」「进度卡片」「要求卡片」「看板」，被问进展、汇报一组核心数字，或确定了一个新项目要把已知信息收拢。怎么做出好看、看得懂的飞书互动卡片，怎么发、怎么更新。

## 什么时候用卡片

- 一组固定结构、会反复汇报或更新的信息：项目要求、进度数字、分组占比。
- 被问「进展如何」「现在多少了」：一张进度卡片放数字和进度条，再配一两句文字说结论和要谁做什么。
- 确定了一个项目（新需求、新批次、新客户要求）：做一张项目卡片，像一个文件夹，集中放已知要求、客户偏好、关键文档链接，之后的判断都以它为依据；有新信息就更新它。
- 不适合卡片的：一句话就能答的、以解释和推理为主的（用文字）、内容很长或要留存讨论的（用飞书文档）。

## 质检进度卡片（Jiaqi Chen 2026-11-24 定）

任何话题、任何群里，只要问到或需要汇报质检进度，一律用卡片，不用一长串文字。metrics 固定写四项：一共多少个、质检了多少个、通过了多少个、驳回（退回）了多少个；还在返修、复检中的另写一项。bars 放「已质检 / 收到」；groups 放分类或供应商占比。

## 两个现成模板（优先用）

模板已经按飞书卡片的「好看的标准」排好版：一个视觉重点（指标卡大数字）、分块清楚、块数不超过 5 个、颜色只取色环上相邻的几种，状态决定主色（进行中蓝、已完成绿、卡住了红、在等黄）。你只填数据：

    {{BIN}}/dafeiyu-card example progress > spec.json   # 看示例，照着填
    {{BIN}}/dafeiyu-card progress spec.json --out card.json
    {{BIN}}/dafeiyu-card project  spec.json --out card.json

进度卡片 spec 的字段：
- title、subtitle（写截至时间和口径，例如「截至 11-23 14:00 · 订单目标 2000 题」）、status（进行中 / 已完成 / 卡住了 / 在等）
- conclusion：一句话结论，放最上面
- metrics：最多 4 个关键数字，每个有 label、value、unit，可加 color（green 表示好、red 表示有问题）和 note
- bars：进度条，每条 label、done、total（例如已质检 / 已收到、已通过 / 订单目标）
- groups：最多 2 组占比（例如 ABC 分类、来源或供应商分组），每组 title 和 items（name、value），画成环形图
- table（可选）：columns 和 rows，明细不超过 10 行；更多的放文档
- next：下一步；links：明细文档链接（name、url、note）

项目卡片 spec 的字段：title、subtitle（写更新时间）、status、goal（一句话目标）、facts（最多 4 个关键信息，比如客户、订单量、截止、负责人）、requirements（项目要求、验收标准、口径）、preferences（客户偏好、忌讳、约定）、docs（关键文档链接）、state（现在到哪了）、next、updated。

## 发送和更新

    {{BIN}}/dafeiyu-say card card.json                     # 发到原对话的话题里，返回消息 ID
    {{BIN}}/dafeiyu-say update-card <消息ID> card.json      # 数字变了就原地更新同一张，不重复发

- 同一个项目、同一件事的进度卡片只发一张，之后原地更新，在工单报告里记下它的消息 ID，下次接着更新。卡片超过 14 天不能更新，要重发。
- 卡片发出后，最终结果仍按规矩写进报告的「给人看的回复」：文字说结论、卡片里有什么、要谁做什么，不要只丢一张卡不说话。
- 卡片里的每个数字和文字消息、文档里的一样要有出处和截至时间，口径写在 subtitle 或 note 里。

## 模板不够用时自己写

先读飞书命令行的卡片说明，按它的工作流和自检清单写，不要凭印象手写：

    lark-cli skills read lark-im/references/card/lark-im-card-create.md
    lark-cli skills read lark-im/references/card/lark-im-card-style.md
    lark-cli skills read lark-im/references/card/card-2.0-schema.md

要点：顶层必须 "schema": "2.0"；table 只能放在 body 根下；图表用 chart（VChart：bar、pie、line），单卡不超过 5 个图表；整张卡不超过 30 KB。发之前按说明里的 P0–P3 逐条自检（符合诉求、只有一个视觉重点、分组清楚、块数 2–5），不过就改。

## 发之前自查

- 扫一眼两秒内能看出：这是什么、最重要的数是多少、要不要谁做什么。
- 数字之间对得上（各分组加起来等于总数，百分比和分子分母一致）。
- 没有题面、答案、内部地址（云存储路径、机器 IP），没有别人的私人信息。
- 演练里加 --dry-run，只看请求不发送。
