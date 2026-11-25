# Morrow Lab 业务介绍和产品目录

## 📌 概览 


**Morrow Lab 为全球前沿模型团队提供可执行数据，评测、RL、SFT 都能用。**当前对外交付 5 条产品线：TB4、TBS、Security、Blender、机器人。每条产品线都配有小样，可直接下载或在线查看。标准交付周期 7 天，单批 300–1,000 题。


<grid>
<column width-ratio="0.500000">
### 陈家棋 Jacky｜创始人 & CEO
Stanford 访问研究员；复旦大学硕士。从事 Agent 与多模态评测研究。MetaGPT、Video-Bench 等核心作者，论文发表在 CVPR、NeurIPS、ICLR、AAAI 等顶会上，曾获得 3 次 Oral。Citation 6000+；GitHub Star 8 万。
</column>
<column width-ratio="0.500000">
### Leon Chen ｜算法、研究负责人
Stanford 计算机系 AI 实验室博士生，专注评测与训练数据 pipeline。Terminal-Bench、OpenThoughts、OpenThoughts-Agent 贡献者。
</column>
</grid>



---

## 🛍️ 数据产品列表

### TB4

Terminal-Bench 4 同类型的终端任务：agent 在容器内完成真实工程操作，结果由独立 verifier 判分。不需要 GPU，强模型也只能做对一部分。

| **产品** | **概述** | **难度指标** | **产能** | **小样** |
|-|-|-|-|-|
| **TB4** | 覆盖软件、科学、安全、ML、硬件、媒体、运维七个领域，如 Prometheus 监控数据崩溃恢复、LUKS2 中断重加密恢复、IPsec 反重放审计、CD 音频纠错恢复。 | 通过率：GPT-6 Luna（max）16%（8/50）；10 题中 5 题 Luna 一次未通过，但每题都有更强模型的通过记录。  <br/>平均步数约 94（中位 63）。  <br/>人类专家用时：3–8 小时。  <br/>检定口径：单次运行是否 full pass。 | 约 500 题 / 7 天 | [申请下载](https://data4agi.feishu.cn/file/TPAPbu1TmoJ57TxQdK1c0zJHnmu) |

### TBS

科研场景的终端任务：agent 在真实实验数据和前沿理论问题上做证明、辨识与控制，交付可审计的程序和结果，由独立程序逐项复算判分。

| **产品** | **概述** | **难度指标** | **产能** | **小样** |
|-|-|-|-|-|
| **TB Science** | 覆盖凝聚态物理（Chern 能带量子度量证书）、热物性测量（真实 FDTR 数据的张量可辨识性）、化工过程控制、POMDP 精确 Bellman 证书等。 | 通过率：GPT-5.6 Sol（max）31%（5/16）；最难一题 Sol 0/4，GPT-6 Astra 1/2。  <br/>P50 步数：141。  <br/>单次运行：18 分钟–8 小时。  <br/>人类专家用时：8–32 小时。  <br/>检定口径：交付程序与结果由独立程序逐项复算。 | 约 500 题 / 7 天 | [申请下载](https://data4agi.feishu.cn/file/HKowbojj7ocuKhxvZcvcSuT3nmh) |

### Security

面向真实代码库的安全工程任务：agent 在限定时间内完成一次发布前审查，按分项 rubric 判分。

| **产品** | **概述** | **难度指标** | **产能** | **小样** |
|-|-|-|-|-|
| **网络安全专家题** | 安全工程师的发布前审查：在 Go 代码库里修复多租户导入、回调签名、审计脱敏和检测状态等安全边界，补回归测试并给出追溯矩阵，分项评分。  <br/>覆盖供应链与依赖导入、身份与租户隔离、检测规则与告警、日志与审计等方向。 | 通过率：DeepSeek V4 Flash 0%，8 次平均分 0.51，均未达到 0.75 的通过线。  <br/>P50 步数：99。  <br/>单次运行：约 40 分钟（最长 3.1 小时）。  <br/>检定口径：分项 rubric，0.75 为通过线。 | 约 200 题 / 7 天 | [申请下载](https://data4agi.feishu.cn/file/NysKbWGf4okD4PxYdgFcVw57n0d) |

### Blender

用代码（Blender bpy）生成可编辑的三维资产与场景，按几何、渲染与镜头相似度自动评分，交付物保留工程与脚本，可二次编辑。

| **产品** | **概述** | **难度指标** | **产能** | **小样** |
|-|-|-|-|-|
| **Video2Blender** | 看视频重建 3D 场景：给一段几十秒的建筑短视频，agent 用 Blender 程序从零搭出场景并渲染出机位相近的 20 秒成片，评分器自己重新渲染后与原视频逐帧比较。  <br/>覆盖古建、现代建筑、室内、室外风景、物品等场景，样题是颐和园佛香阁。 | 评分综合感知相似度、结构相似度、边缘、颜色、光流和镜头覆盖；完整重建工程得分约 0.41（满分 1）。  <br/>空工程、贴图平面、拿原视频冒充导出均为 0 分。  <br/>检定口径：重渲染后与原视频逐帧比较。 | 300–500 题 / 7 天 | [申请下载](https://data4agi.feishu.cn/file/MFrFbccN8okukoxsfRIcj6O2nyj) |
| **Image2Blender** | 按参考图片或视频重建可编辑的 Blender 场景，保留工程、脚本和渲染视频，可直接二次编辑。  <br/>覆盖住宅、别墅、海岸别墅、古建等场景；正式生产使用客户提供或已授权的素材。 | — | 约 500 题 / 7 天 | [申请查看 3D 场景展示](https://data4agi.feishu.cn/docx/AMAJd7ejeosbIexfMqMcwWY5ndg) |
| **Text2Blender** | 按文字描述用 Blender 程序搭场景，几何、材质、灯光全部由代码生成，样题是中世纪餐厅（桌布用布料模拟）。  <br/>覆盖室内、建筑、道具等场景，按部件尺寸、位置、朝向和重渲染后的构图色调自动评分。 | 人类专家用时：约 4 小时（初级约 15 小时）。 | 约 500 题 / 7 天 | [申请下载](https://data4agi.feishu.cn/file/MqYubIixWoWtq3xF7GYc1xxPnxg) |
| **室内场景数据** | 户型图到可编辑室内场景：每套含户型图、Blender 工程、效果图和元数据（面积、预算、家具清单）。 | — | 约 500 题 / 7 天 | [申请查看室内场景样例](https://data4agi.feishu.cn/docx/Bet6dpPFvoO6xbx326LcwpLvnKh) |

### 机器人

真实采集的第一人称数据，用于机器人全身动作与灵巧手操作学习。

| **产品** | **概述** | **难度指标** | **产能** | **小样** |
|-|-|-|-|-|
| **第一人称全身动作** | 5 路同步相机、全身骨骼和头显位姿，MCAP 格式交付，可直接用于人形机器人动作学习。 | — | 按采集需求排期 | [申请下载](https://data4agi.feishu.cn/file/NmxEb1svNoKg4LxwJCrcL8QLnzX) |
| **第一人称视频与 3D 手部重建** | 第一人称活动视频，可附逐帧双手 3D 重建，适合灵巧手操作学习。 | — | 按采集需求排期 | [申请下载](https://data4agi.feishu.cn/file/AFTbblbH8ong8QxMh2Bcy8yonjd) |