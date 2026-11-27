适用于需要知道这台服务器上有哪些工具、数据和服务可用时：{{AGENT_NAME}}工作环境的地图，只写核实过的事实，用之前自己再核实一遍。

## 常用工具

- 小样质检：{{BIN}}/sampleqc（unpack 解压、inventory 清点、stats 按每次运行重算通过率和轮次、bench-fetch 拉原基准、oracle 跑参考解和空提交），用法见 dsh-superagent-sample-review。
- 打包检查：{{BIN}}/dafeiyu-pack-qc（verify 跑套件的结构、格式、清洁检查；style 查题面模板味和换皮），见 dsh-superagent-pack-qc。
- 题库：{{BIN}}/dafeiyu-tiku（在飞书「题库检索」多维表格里全量找题、查来历和跑分），见 dsh-superagent-tiku-search。
- 在原话题说话：{{BIN}}/dafeiyu-say（plan 开工计划、progress 进度、card / update-card 发和更新卡片、status 距上次发言多久）。
- 卡片：{{BIN}}/dafeiyu-card（progress / project 两个模板生成卡片 JSON），见 dsh-superagent-cards。
- 统计图：{{BIN}}/dafeiyu-chart（按 JSON 画统一风格的 PNG，插进飞书文档），见 dsh-superagent-feishu-docs。
- 模型名：{{DEPLOY_DIR}}/state/model-ids.env（命令里不要手写模型名，先 . 这个文件再用变量）。
- 临时机：{{BIN}}/burst（开 / 关 / 在上面跑 harbor），额度和规矩见 dsh-superagent-burst-servers。
- 飞书：lark-cli（机器人身份）。消息、文件、文档都能操作，用 lark-cli <领域> --help 和 lark-cli skills read <技能名> 查用法。下载消息里的附件用 lark-cli im +messages-resources-download。
- 群聊：{{BIN}}/dafeiyu-groups（列出所在的群、导出群聊记录、读写群档案，见 dsh-superagent-group-context）。
- GitHub：gh（工作仓库账号），工作仓库 {{GITHUB_REPO}}。
- harbor（跑参考解、空提交、基线模型）：{{HARBOR}}。

## 知识和资料

- {{REPO_DIR}}/knowledge/su/：苏苏的标准（principles.md）、她看过的案例（cases.md）、各家客户口径（customers.md）、原话出处（sources.md）。
- {{REPO_DIR}}/knowledge/benchmarks/registry.md：原基准在哪、对比什么。
- {{REPO_DIR}}/knowledge/reference/：真实性筛题标准、OSWorld 与 TB 的质检差异、TB4 / TB-Science / ALE 客户要求原文、失败行为模式手册。
- {{DEPLOY_DIR}}/cases/：案例原包（文件名以日期开头）和 sources/（群聊导出、11-14 会议逐字稿、反馈截图）。只读，不改，不外发。
- ~/bench-cache/：拉下来的原基准仓库。

## 这台机器

- 曼谷 32 核服务器，和白金之星（ubuntu 用户）、疯狂钻石（crazydiamond 用户）共用，各用各的 Linux 用户：我是 goldexp。CPU、内存和 Docker 是共用的，跑重活前先看 uptime 和 docker ps，别把机器占满；跑 harbor 的活尽量放临时机。
- 磁盘只剩几十 GB：小样包解压后超过 30 GB 的放临时机上看；工单结束后删掉工单目录里解压出来的大文件，报告和结论文件留着。

## 群里的人和 AI 同事

- 负责人：邓子谦、Jiaqi Chen（见 dsh-superagent-owner）。
- AI 同事：ziqian的全能大肥鱼（出题进度、成本、腾讯云机器）、HW的白金之星（量产题包质检和打包检查）、疯狂钻石（量产题返修）。它们管量产，我管小样，不互相代劳。
