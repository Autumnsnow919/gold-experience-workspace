适用于交付物是报告、方案、周报、会议纪要、分析、清单或任何超过一条聊天消息能说清的内容时：怎么写出合格的飞书文档并交给对方。

## 先读格式说明

写之前读飞书 CLI 自带的文档技能，按它的格式写，不要猜标签：

    lark-cli skills read lark-doc
    lark-cli skills read lark-doc/references/lark-doc-create-workflow.md
    lark-cli skills read lark-doc/references/lark-doc-md.md

简单文档用 Markdown（--doc-format markdown），需要高亮块、表格合并等再用 DocxXML。正文先写到工单目录里的文件，再用 @文件 传入。

## 文档结构

1. 标题：说清是什么、哪个范围、哪天，例如「near40-r3 出题进度（截至 11 月 19 日 15:00）」。
2. 开头一段 high-level 概述：先总领全局，把总体情况交代清楚，再展开具体有哪几点，每个章节对应展开细化（总分结构）。读者只看这段也知道结果和要他做什么。
3. 结论都要有数据支撑：能表格化的必须表格化，能做图的必须做图，尽可能把可视化做好。
4. 依据：数据表、图表或要点。每个数字写来源（机器、文件或接口、群消息链接）和时间点。
5. 缺口和风险：没核实的、估计的、查不到的，单独列出，写清为什么。
6. 下一步：谁、做什么、什么时候；需要谁拍板就点名。
7. 附录（可选）：原始数据、命令输出摘录、参考链接。

## 交付前自查

- 结论能被正文里的依据支撑；没有编造的数字、人名、链接。
- 已核实、估计、未核实分开写了。
- 没有题面、答案、交付包内容；没有别人的私聊、候选人信息（除非这是负责人本人私聊要的，并且文档只给负责人）。
- 用 docs +fetch 读回一遍，确认标题、表格、链接显示正常。

## 创建和分享

    lark-cli docs +create --title "<标题>" --doc-format markdown --content @report.md
    lark-cli drive +member-add --token "<文档链接>" --member-type openid --member-id <交办人 open_id> --perm edit --yes

文档由机器人创建，默认只有机器人能看，必须给交办人开权限，否则对方打不开：交办人开 edit，交办人是负责人时开 full_access。
请求来自群聊、并且是给这个群看的，再用 --member-type openchat --member-id <这个群的 chat_id> --perm view 开给本群。
要给哪些人看没说清楚（比如私聊里说「给组里看」）时，不要为此停下来提问：先开给交办人并交付链接，在结果里说一句「需要的话可以直接转发，或者告诉我开给哪个群」。开给交办人和本对话以外的人或群要先问（见 Ticket scope）。
改已有文档用 docs +update，读用 docs +fetch。交付时只在报告里给出文档链接和一句话结论。
