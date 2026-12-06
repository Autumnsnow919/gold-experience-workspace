# 原基准在哪、怎么拿、质量规范看哪里

拿到小样后先判断它对标哪个基准，再用 /home/goldexp/gold-experience-deployment/agent/bin 里的 sampleqc bench-fetch <名字> 把原基准拉到本机缓存（/home/goldexp/bench-cache/），和小样对比。下表的仓库地址 2026-11-25 用 GitHub 接口核实过；用之前看一眼仓库最近有没有改名、迁移。

| 名字（bench-fetch 用） | 是什么 | 官方仓库 | 论文 / 说明 | 质量规范要看的地方 |
|---|---|---|---|---|
| tb | Terminal-Bench 主线（TB4 为当前版本） | github.com/harbor-framework/terminal-bench（旧版 terminal-bench-1、terminal-bench-2、terminal-bench-2-1 各自独立仓库） | www.tbench.ai/news/terminal-bench-4-0 | 发布说明里的任务修复、资源校准、移除饱和任务、语义化版本（主版本变要重跑，判分次版本变要重判） |
| tbs | Terminal-Bench-Science | github.com/harbor-framework/terminal-bench-science | 仓库 README 和任务说明 | 任务格式（instruction / environment / solution / tests），科学领域分布；客户版要求见 reference/customer-tbs-delivery-requirements.md |
| ale | Agents' Last Exam | github.com/rdi-berkeley/agents-last-exam | arxiv.org/abs/2606.05405；仓库 docs/releases/v1.1-task-review.md；每题 tasks/<领域>/<题>/task_card.json | 真实专业软件 + 行业 know-how；CLI 和 GUI 结合；先过门槛再评分；数值要结果自证；交付清单缺一不可；平均时长（effort max 60 分钟以上）；Linux / Linux VM / Windows VM 三种环境 |
| osworld | OSWorld（2.0 为当前版本） | github.com/xlang-ai/OSWorld | OSWorld 2.0：arxiv.org/abs/2606.29537，§2.1.2–2.1.4 | §2.1.3 细粒度部分奖励（平均每题 27.25 个检查点，按最终状态打分，允许不同合法路径）；§2.1.4 独立人工完成、奖励漏洞和误判双向审查；自托管服务保证可复现 |
| osworld-science | OSWorld-Science：科学软件 + 计算机操作 | github.com/DiscoAILab/OSWorld-Science | 仓库 README | 科学软件里的 GUI 操作；CUA 和 CLI 读取状态的一致性 |
| critpt | CritPt（物理研究级推理） | github.com/CritPt-Benchmark/CritPt | 仓库 README | 专家复核、冻结评测配置（裁判模型写进 run manifest） |
| edgebench | EdgeBench（字节 Seed，真实环境学习） | github.com/ByteDance-Seed/EdgeBench | 仓库 README | 真实环境；客户少，单价高 |
| tb-pro | Terminal-Bench Pro（阿里） | github.com/alibaba/terminal-bench-pro | 仓库 README | 阿里偏重难度 |

不在表里的基准：先在 GitHub 和 arXiv 搜官方仓库和论文，核实是官方的（作者机构、star 数、论文里给的链接），再拉。找不到官方来源，就在报告里写「没找到原基准，未做对标」，不用相似的题冒充。

## 对比什么

1. 题型和考点：小样每道题，在原基准里找最像的 1～3 道。像到「换了名字的同一道题」就是抄袭风险（苏苏：要深度换皮，比如骨骼绑定换成面部骨骼绑定）；完全找不到对应方向，要说明为什么属于这个基准。
2. 难度：原基准公布的各模型成绩（论文表格、leaderboard）。小样用同一个模型跑出来的通过率，应该不高于原基准里同类题的水平；明显更容易就是难度不够。
3. 质量粒度：原基准的判分写到多细（检查点数量、部分分、容差、是否重放工程文件），小样的判分至少同样细。
4. 交付结构：原基准每题带哪些文件（task_card、参考解、评测脚本、元数据），小样是否齐全。
5. 分布：原基准的领域 / 子领域分布、时长分布。这是量产（整批题）的要求，小样只看每道题落在原基准哪个领域、时长是否在原基准常见范围内，不比整体分布。

达到原基准的水平才算及格（总体评价「较好」）；要评「非常好」，至少在一项上明显好于原基准（更真实的素材、更细的判分、更有区分度的成绩），并且这一项在报告里能用证据讲清楚。
