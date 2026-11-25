什么样的题算真实：筛题标准


**一句话判断：**把题拿给这个领域的从业者看，他会不会说"这就是我上周干的活"。会，就是真实的题；他要先花十分钟读懂一份规格书，再问"谁会这么干"，就不是。


我们要的题，是真实行业专家在真实工作里会遇到、会亲手做的那种。真实感不是题面写得像不像人，而是三件事同时成立：**问题本身在现实里会发生**，**给的素材是真东西或者和真东西一模一样**，**解题要用到这个行业的专业判断**。三样缺一样，内行人一眼就能看出来是编的。本文用于筛 Terminal-Bench 系列（TB3 / TB4 / TB-Science）的题目。

# 真人专家出的题长什么样

## 题面像交接，不像规格书

公开 Terminal-Bench 里真人写的题，题面中位数 100～200 词，三分之一用"我们""你"的口吻。只说现象和目标，约束和格式放在环境里的 README 或文档里，让 agent 自己去读。


**真人题的典型写法：**"我们把 agent 迁到 vLLM 上跑 DeepSeek-R1 之后，客户端偶尔收到损坏的流式回复，有时答案被错误切段，有时下游 JSON 解析失败。找到并修好这个 bug，代码在 /app/vllm。"



**流水线题的典型写法：**"Repair the offline recovery publisher so that … (下接 15 条 must)。All malformed, corrupt, ambiguous, missing, or unsafe input fails closed … Build the entire release in a private sibling staging directory, fsync files and the directory, and replace the live directory transactionally."


## 素材是真东西，或者和真东西一模一样

最好是真实仓库、公开数据集、真实抓包或仪器记录，而且是解题**必须读的输入**，不是放在 reference 目录里当摆设。合成数据不是不行，但格式、尺度、脏数据的样子要和真的一致：真实的图纸尺寸不会全是整数，真实的站点不会叫 PUB00、PUB01，真实的仓库不会只有 5 个文件 100 行。

## 问题是一线人员会遇到的原样问题

登录用户拿到了匿名用户的缓存、清缓存没清干净、回源请求暴增，这是 CDN 事故的真实原型。反面是为了出题造出来的业务："晶体学组认证 Voronoi 胞归属""市政光纤运营商发布最小权环基"，算法是真的，但没有人这么干活。

## 解题要用到行业里的专业判断

好题的坑是内行人才知道的：膜片钳桥接补偿的单位、mbox 里 Content-Length 优先于 From 行反转义、NSEC3 参数轮换期间多套参数共存、图纸只认发布索引里登记的版本而不是更大的修订号。这些细节是真实感的主要来源，比题面文风重要得多。

## 难度来自问题本身，不是条款数量

真题难在要读懂一个有历史的系统、在多个层次的交界处找到问题。假难是把 15 条不变量堆在题面里，漏一条就挂。好的卡位是强模型多次运行能过一半以上，弱模型基本过不了，成功轨迹长度在几十到一两百步。

# 流水线题的典型特征

下面这些是我们自己库里反复出现的模式，也是内行人识别"机器出的题"的依据。**命中两条以上就要换题或重写。**

| 特征 | 怎么看出来 |
|-|-|
| 题面套路固定 | "恢复导入后出了事故 → 列 10～20 条不变量 → 原子发布、逐字节一致、失败关闭"。每百词里 offline、frozen、deterministic、byte-for-byte、incident、atomic 这类词出现 5 次以上，公开真人题不到 1 次。 |
| 模板段落 | 题面超过 300 词，带着 Boundaries、Verification 这种每题一字不差的段落，或者题面本身是一段 JSON schema。 |
| 缩微复刻环境 | 题面说的是 Vite、SurrealDB、Cilium 这种真实项目，打开只有几个文件几百行，还自称 compact offline model of。 |
| 生成的数据 | 文件里写着 deterministic synthetic，或者只有一个 generate_data.py，或者尺寸、编号、站名一看就是凑的。 |
| 为出题造业务 | 纯算法题套一个"某某实验室""某某运营商"的壳，或者让人自己写一个数据库约束引擎。现实里人会用现成的库，不会重写。 |
| 难度靠条款堆 | 上界模型多次运行只过 1/4 甚至 0/4，不是因为问题难，而是验证器卡了一个题面里都没说清的边界。 |
| 生成工具痕迹 | author 写着 OpenAI Codex、Terminal-Bench Factory、占位邮箱，Dockerfile 校验预装的 Claude Code 版本。外发前必须清掉，但清掉不等于题就真了。 |

# 筛题打分表

每题按五个维度评，前三项各 1～5 分，难度卡位直接写数字，领域归属写清楚不打分。

<table><colgroup><col/><col/><col/><col/></colgroup><thead><tr><th vertical-align="top">维度</th><th vertical-align="top">1 分</th><th vertical-align="top">3 分</th><th vertical-align="top">5 分</th></tr></thead><tbody><tr><td vertical-align="top">素材真实性</td><td vertical-align="top">几 KB 手写或脚本生成，文件里自称 synthetic</td><td vertical-align="top">带真实参考资料（RFC、开源源码、公开数据），但主输入是合成的</td><td vertical-align="top">真实数据或真实仓库是必须解析的主输入</td></tr><tr><td vertical-align="top">需求真实性</td><td vertical-align="top">为出题造的业务壳</td><td vertical-align="top">问题有现实对应，但流程是出题人设计的</td><td vertical-align="top">一线从业者会遇到的原样问题，坑都是真坑</td></tr><tr><td vertical-align="top">领域专业度</td><td vertical-align="top">通用编程就能做</td><td vertical-align="top">要懂一些领域概念</td><td vertical-align="top">要该领域专家才知道的细节和惯例</td></tr><tr><td vertical-align="top">难度卡位</td><td colspan="3" vertical-align="top">不打分，直接写：上界模型 通过/次数，下界模型 通过/次数，成功轨迹长度。好 = 强模型多次过半、弱模型接近 0；单次 = 形状对但各只跑 1 次；缺下界 = 没跑弱模型；上界偏低 = 强模型 ≤ 1/4；无区分 = 两边都没过。</td></tr><tr><td vertical-align="top">领域归属</td><td colspan="3" vertical-align="top">写清产品线（TB3 / TB4 / TB-Science）和 task.toml 的 category / subcategory。</td></tr></tbody></table>


**外发门槛：**素材 + 需求 + 专业三项合计 ≥ 12，且需求真实性 ≥ 4；卡位为"好"或"单次"。合计 9～11 的题可以改后再评，8 分以下不要花时间改。
筛题时把题面前 300 字、环境文件清单和主数据文件的前几行截图贴在打分旁边，别人复核时不用再解包。


# 我们库里的正例和反例

都是 10 月 17 日那轮评审里看过的题，完整评分见评审页。

| 题 | 判定 | 原因 |
|-|-|-|
| battery-pack-diagnosis-v2（TB-Science） | 正例 | 全库唯一真实数据参与计算的题：马里兰 CALCE 实验室 2015 年的真实 OCV 测试工作簿是必须解析的输入，电池包诊断是 BMS 工程师的真实工作。缺点是题面 1172 词太长。 |
| origin-cache-repair（蚂蚁 0819 包） | 正例 | 题面 66 词。事故报告写的是"14:03 登录请求拿到了匿名的英文正文""回源 17 次"，Vary、Age 修正、stale-on-error、并发合并都是 HTTP 缓存标准里的真东西。缺点是网关是自写的 334 行，不是 nginx。 |
| neuron-sweep-audit（TB4） | 正例 | 以电生理值班工程师身份写，刺激区间偏移、桥接补偿单位用错、重放被算成新扫描，是神经科学实验室真实会出的事。带了真实 ABF 记录，但只做参考。 |
| ab-update-recovery、pcapng-reassembly、dnssec-proof-cache（蚂蚁 26 题包） | 正例 | 题面 60～150 词直接指向代码，领域是嵌入式引导、网络取证、DNSSEC，坑都是内行坑。缺点是没有真实固件或真实抓包。 |
| arrow-ipc-recovery（TB3 三题版） | 反例 | 题面 944 词，是一份完整规格说明书；"按版本号选重放、发布 8 个文件"是出题人设计的流程。上界只过 1/4。 |
| lattice-voronoi-certificates、dag-pebbling、minimum-cycle-basis | 反例 | 理论算法题套了个业务壳，没有人这么干活。 |
| Meta 176 题里的 Vite、SurrealDB、Cilium 等 | 反例 | 问题来自真实 PR，但"仓库"只有 5 个文件 101 行，每题一段相同的 Boundaries 套话，Dockerfile 校验预装的 Claude Code 版本。内行人打开环境就知道是假的。 |
| cellwise-ciliation-contrast、mri-scanner-harmonization | 反例 | 数据文件自称 deterministic synthetic，或者只有一个 generate_data.py，题面还要求"不要做生物学解释"。 |

# 怎么把真实感拉上去

两个方向能把真实感拉到公开 Terminal-Bench 的水平：

1. **公开真实数据集做主输入。**像 battery 那样，把 CALCE、NOAA、COD、SNOTEL、PhysioNet 这类公开数据直接做成必须解析的输入，题目围绕真实数据里真实存在的问题来设计。
2. **真实仓库修前版本。**像公开题那样，直接给真实仓库修复前的版本，题面只说现象。现成线索是 Meta 那批题，问题本身来自真实合并过的修复，只差把缩微环境换成真仓库。

以上两条都要重新出题，不是从现有库存里筛就能得到的。