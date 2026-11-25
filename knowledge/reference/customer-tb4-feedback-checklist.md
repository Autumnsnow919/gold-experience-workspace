# TB4 终端 Coding Agent 任务采购规范与反馈问题核查清单

---

## 一、交付目录结构

### 1.1 整批交付总览

```
交付包名称/
├── README.md                 # 整批说明与逐题入口（中文）
├── quality_report.md         # 总质检报告
├── difficulty_report.md      # 总难度、模型表现与通过率
├── diversity_report.md       # 领域、子域与多样性报告
├── feedback_response.md      # 反馈处理及实际验证范围
│
├── tasks/
│   └── <完整task_name>/      # 每题一个完整任务目录（详见 1.2）
│       ├── instruction.md    # 题面
│       ├── task.toml         # 任务配置
│       ├── README.md         # 单题详细说明（英文）
│       ├── environment/      # 环境、源码、输入数据及依赖
│       │   ├── Dockerfile
│       │   ├── LICENSE       # 需随环境分发的许可证
│       │   └── ...
│       ├── solution/         # 参考解
│       │   └── ...
│       └── tests/            # 验证与评分程序
│           └── ...
│
├── quality/
│   └── <题号>/
│       └── qc_report.md      # 单题完整 Rubric 质检报告
│
├── trajectories/
│   └── <完整task_name>/
│       └── trajectory_report.md  # 单题全部尝试、通过率及失败分析
│
├── metadata/
│   ├── task_inventory.json   # 完整任务清单
│   ├── trial_metrics.csv     # 逐次运行统计
│   ├── results-index.json    # 结果与报告索引
│   └── file_manifest.json    # 文件清单、大小及哈希
│
└── validation/               # 可选：有真实非轨迹工程材料才保留
    └── <实际证据布局>
```

**顶层文件说明：**

| 文件 | 说明 |
|-|-|
| README.md | 整批说明与逐题入口（中文） |
| quality_report.md | 总质检报告 |
| difficulty_report.md | 总难度、模型表现与通过率 |
| diversity_report.md | 领域、子域与多样性报告 |
| feedback_response.md | **反馈处理及实际验证范围（⭐ 重点）** |

**文件夹说明：**

| 文件夹 | 内容说明 |
|-|-|
| tasks/ | 每题一个完整的 Harbor 任务目录（单题格式见下节 1.2） |
| quality/ | 按题号组织的单题 Rubric 质检报告（qc_report.md） |
| trajectories/ | 按任务名组织的单题全部 rollout 轨迹、通过率及失败分析 |
| metadata/ | 任务清单（task_inventory.json）、逐次运行统计（trial_metrics.csv）、结果索引（results-index.json）、文件哈希清单（file_manifest.json） |
| validation/ | 可选：有真实非轨迹工程材料才保留（如 Oracle、Node 等运行证据） |

### 1.2 单题任务目录格式

`tasks/` 目录下，每个任务目录（完整 task_name）须遵循以下标准结构。task_name 使用全小写字母与连字符，连字符分词不超过 3 段（如 `arrow-ipc-recovery`），且与目录名一致。

```
<完整task_name>/
├── instruction.md       # 给 Agent 的英文题面
├── task.toml            # Harbor 任务配置、元数据、资源与 artifacts 声明
├── README.md            # 面向评审员的英文交付说明（禁止提供给 Agent）
├── environment/         # Agent 运行容器：Dockerfile、源码、输入数据及依赖
│   ├── Dockerfile
│   ├── LICENSE          # 第三方许可证统一放这里
│   └── ...
├── solution/            # Oracle 标准参考解
│   └── ...
└── tests/               # 独立判分容器：验证与评分程序
    └── ...
```

**README.md 必须包含以下四个英文二级标题并完整撰写：**

- `## Difficulty explanation`
- `## Solution explanation`
- `## Verification explanation`
- `## Relevant experience`

**任务顶层白名单**：目录顶层仅保留以上 6 项（instruction.md、task.toml、README.md、environment/、solution/、tests/），不得有额外文件。LICENSE 等需随环境分发的文件放入 `environment/LICENSE`。

---

## 二、整体质检流程

> **核心原则：反馈问题零容忍 → 采购要求全满足 → Rubric 适当放宽**

```
出题完成
    │
    ▼
第一步：采购要求合规性核查
  （格式、环境、判分、难度、原创性等全部采购要求逐项核对）
    │
    ▼
第二步：甲方反馈问题核查 ⭐ 最高优先级
  （12 项反馈问题逐题排查，确保已反馈问题完全不存在；
   任何一项不通过即该题不合格，必须修复或替换）
    │
    ▼
第三步：官方 Rubric 核对
  （35 条实现 Rubric 维度核查，可适当放宽，
   不影响核心质量的条目可酌情通过）
    │
    ▼
第四步：rollout 轨迹交付
  （下界模型 5 次 + 上界模型至少 1 次成功轨迹，
   禁止通过追加 rollout 筛选失败轨迹伪造达标）
    │
    ▼
最终交付
```

**优先级说明：**

- ⭐ **反馈问题 = 一票否决**：之前反馈过的问题绝对不能再出现，发现即该题作废
- 采购要求 = 基础门槛：全部满足才进入下一环节
- 官方 Rubric = 参考维度：核心项必须通过，边缘项可适当放宽

---

## 三、采购要求要点梳理

### 3.1 出题范围与原创性

- **题型**：对标 Terminal-Bench 4.0，Agent 在独立 Linux 容器终端环境中端到端完成复杂软件工程任务
- **网络策略**：全程断网（no-network）
- **原创性**：所有任务须原创，基于真实工程代码仓库/二进制/真实业务数据构造；不得取自公开 benchmark（Terminal-Bench、SWE-bench、DeepSWE、ProgramBench、Cybench、CyberGym 等）、公开 CTF 或现成 Issue/PR
- **禁止 AI 批量套壳**：题目须源自出题人真实工程或科研经验；AI 辅助须逐题披露使用方式
- **领域分布**：7 个一级领域（Software 27.3%、Science 21.2%、ML 16.7%、Operations 13.6%、Security 7.6%、Hardware 7.6%、Media 6.1%），单领域允许 ±3% 浮动

### 3.2 格式与环境要求

| 要求项 | 具体内容 |
|-|-|
| **单步单容器** | 全部为 Single-step 单容器任务，一次完整指令交付 |
| **不依赖 ENTRYPOINT** | 运行与判分不得依赖 Dockerfile ENTRYPOINT 自动执行 |
| **全离线** | 镜像构建、Agent 作答、独立判分全程不得访问公网 |
| **纯 CPU** | 所有任务须在纯 CPU 环境下运行，gpus = 0 |
| **镜像平台** | linux/amd64，基础镜像以 digest 锁定版本 |
| **依赖锁版本** | pip/uv 等包管理器依赖须锁死具体版本号 |
| **镜像体积** | 单个镜像压缩后 ≤ 5 GB（重型任务 ≤ 15 GB 且占比 ≤ 10%） |
| **并发安全** | 支持多实例并发运行，不得占用固定端口或跨实例共享状态 |
| **防泄漏** | environment/ 镜像中绝对不得包含 solution/、tests/、README.md 或任何可直接推出答案的内容 |

### 3.3 task.toml 必填项

| 字段 | 要求 |
|-|-|
| 顶层 artifacts | 仅声明判分器需从 Agent 容器提取的具体产出文件路径 |
| `[metadata] author_name` | 乙方出题人编号 |
| `[metadata] category / subcategory` | 一级领域（7 选 1）与二级子域 |
| `[metadata] difficulty` | Level 3 或 Level 4 |
| `[metadata] expert_time_estimate_hours` | ≥ 2.0 小时 |
| `[metadata] 溯源字段` | source_repo、source_commit、license、ai_assistance |
| `[agent] timeout_sec` | 常规 ≤ 7200s（2h），重型 ≤ 10800s（3h） |
| `[verifier] timeout_sec` | ≤ 900s（15min） |
| `[verifier] environment_mode` | 强制 "separate"（独立容器判分） |
| `[environment] build_timeout_sec` | ≤ 1800s（30min） |
| `[environment] cpus / memory_mb / storage_mb` | 上限 4 核 / 8192 MB / 20480 MB |

### 3.4 题面（instruction.md）

- 英文手写、自包含，仅描述任务目标、输入输出契约、环境限制
- 容器内文件路径必须使用绝对路径
- 契约完备：测试校验的每一项要求都必须在题面中明确定义
- 末尾标准收尾句：`You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.`（N = agent timeout_sec）

### 3.5 独立判分与参考解

- **独立判分容器**：必须提供 tests/Dockerfile 与 tests/test.sh；测试工具与隐藏测试真值在构建阶段预装，严禁运行期联网下载
- **二值奖励**：最终 reward 严格为 0 或 1，同时输出 CTRF 标准 JSON 报告及每个子检查项明细
- **禁止事后补救计分**：所有轨迹必须附带当次 Trial 原生生成的 verifier 判分结果，不接受 recovered 分数
- **参考解真实计算**：solve.sh 须通过真实代码执行生成产物，严禁硬编码 echo/cat 最终结果

### 3.6 质量门禁（自动化）

| 检查项 | 通过标准 |
|-|-|
| 格式与静态检查 | harbor check 通过，task.toml 必填齐全、README 四小节完整 |
| 镜像构建 | environment/ 与 tests/ 镜像离线构建成功 |
| Oracle 校验 | 连续 3 次 harbor run -a oracle，reward 均为 1.0 |
| Nop 校验 | harbor run -a nop，reward 为 0.0 |
| 断网运行 | 无公网条件下，Oracle 校验与判分正常通过 |
| 并发运行 | 多实例同时运行 Oracle，全部通过且互不干扰 |
| 环境卫生与防泄漏 | environment/ 镜像中无 tests/、solution/、README.md 残留 |
| 资源合规 | 配置不超上限，运行中无 OOM 或磁盘耗尽 |

### 3.7 难度要求

- **准入等级**：仅接收 Level 3（有挑战且可解）和 Level 4（真正极难）
- **下界模型**：GPT-6 Luna（最高推理强度档位），k=5 次独立运行
- **硬性准入线**：单题下界模型通过率 **≤ 2/5**
- **0/5 时需上界证明**：下界 0 次通过时，须提供上界模型至少 1 条原生 Reward=1 成功轨迹
- **上下界同基线**：两个模型必须在完全相同的 Harbor 版本、Agent 脚手架版本、超时/资源配置下运行

### 3.8 验收标准

| 情形 | 处理 |
|-|-|
| 自动化检查不通过率 > 2%，或抽检缺陷率 > 5% | 整批退回 |
| 致命缺陷（镜像无法构建、Oracle 不稳定、Nop 不为 0、可作弊绕过、依赖外网、重复/模板化造题、含恶意代码） | 该题作废，补交新题 |
| 严重缺陷（题面歧义、表层判分、假难度、难度不达标、仅提供 recovered 分数） | 乙方返修，重新验收 |
| 轻微缺陷（元数据缺失、资源不合理、README 表述不清） | 乙方修改，不影响合格判定 |
| 同一任务累计返修两次仍不合格 | 作废并补交新题 |

---

## 四、甲方反馈问题核查清单 ⭐ 最高优先级

> **以下 12 项为甲方已反馈过的问题，必须逐题核查，确保完全不存在。任何一项不通过，该题即不合格。**
> 
> **核查结果须写入 `feedback_response.md`，逐题列明每项是否通过、核查人、核查时间。**

### 1. 防作弊隔离检查：空目录不能成为失败依据

- **问题**：仅依据 `/solution` 路径存在性判定隔离失败，导致正常空目录也被判零分
- **明确要求**：

  - 禁止仅用 `pathlib.Path("/solution").exists()` 判定隔离失败
  - 改为检查目录下是否存在实质文件或泄漏内容（如 `any(pathlib.Path("/solution").iterdir())`）
  - 保留防作弊隔离意图，不得直接取消隔离检查
  - 候选目录有效性和符号链接检查不得一并删除
- **核查方法**：分别测试 `/solution` 不存在、存在但为空、存在违规文件三种状态；空目录不应误判

### 2. 参考解脚本：启动目录自包含，且执行本身成功

- **问题**：solve.sh 依赖当前工作目录，从非预期目录启动时报错退出
- **明确要求**：

  - 脚本开头显式 `cd` 到正确工作目录
  - task.toml 的 `[environment.env]` 中补充 `PYTHONPATH`
  - 不依赖执行器默认继承 Dockerfile 的 WORKDIR
  - 参考解正常完成时须返回 exit 0
- **核查方法**：从任务工作目录及另一个目录（如 /tmp）分别以绝对路径启动脚本，检查退出码和验证分数

### 3. 初始环境：移除预生成输出，避免静态真值暴露

- **问题**：初始环境的 out/ 中预置了输出文件，可能暴露答案
- **明确要求**：

  - 初始环境构建时移除预生成的输出产物
  - 输出应仅在 Agent / Oracle 运行之后生成
  - 不得以"验证时会重新计算"为由保留初始结果文件
- **核查方法**：检查全新构建的初始容器，确认解题后才生成的结果文件尚不存在

### 4. 参考解实现：禁止向候选模块夹带私有评分逻辑

- **问题**：参考解通过辅助脚本把私有测试核心逻辑拼接到候选模块，判分时加载修改后的模块
- **明确要求**：

  - 重构 solution/ 和候选实现
  - 移除把见证回放/评分逻辑拼接到候选模块的做法
  - 消除参考解与私有测试核心逻辑的代码重合问题
  - 核查公开契约是否完整说明相关校验要求
- **核查方法**：比较候选实现与私有测试中的关键函数，确认不是将同一评分逻辑换名后注入

### 5. 难度校准：充足探索预算，禁止追加 rollout 筛选失败轨迹

- **问题**：放宽步数后通过率上移；或通过反复追加 rollout 挑选失败轨迹伪造低通过率
- **明确要求**：

  - 难度校准须预留充足的 Agent 探索步数预算，不得因步数提前截断低估真实通过率
  - **禁止**为获得所需失败记录而反复追加 rollout，再从中挑选 reward=0 的轨迹提交
  - 不得删除、隐瞒成功 rollout，或只提交失败记录
  - 达到 3/5 及以上后，应调整题目本身并重新完整校准，不能靠继续抽取失败轨迹"达标"
- **核查方法**：检查完整 rollout 清单、原始轨迹及难度报告，核对是否存在追加运行后替换成功样本、遗漏成功记录的情况

### 6. 公开契约：复核反复拦截所有尝试的检查项

- **问题**：多道任务失败记录集中停在相同检查项，可能存在隐式规格卡点
- **明确要求**：

  - 对高频拦截特定检查项逐一复核
  - 确认对应要求在 instruction.md / CONTRACT.md 中有明确、无歧义的公开说明
  - 排除必须猜测隐藏规则才能通过的隐式契约陷阱
- **核查方法**：建立"失败检查项—实际要求—公开契约位置"对应表；要求未公开则补齐，测试超契约则纠正

### 7. Verifier / CTRF：固定分母，测试组独立执行与记账

- **问题**：首个失败就抛异常终止，后续检查项未写入 CTRF，导致通过与失败时总测试数不同
- **明确要求**：

  - 按顶层测试组（Test Group）固定 CTRF 检查项列表
  - 每个测试组独立捕获异常，分别记录 passed 或 failed
  - 无论候选在哪一步失败，CTRF 总测试数/分母保持恒定
  - 不得因首错中断而丢失后续测试组记录
  - 避免大面积 skipped 或分母截断
- **核查方法**：运行参考解、NOP、早期失败、后期失败四种情况，核对 CTRF 顶层测试组名称和总数一致

### 8. 非 root 镜像：切换用户前完成目录预建与授权

- **问题**：非 root 运行用户无权限创建标准挂载点或日志目录，初始化 Permission denied
- **明确要求**：

  - 若声明非 root 用户，须在切换至该用户前，以 root 身份创建以下目录并授权：
  
    - `/tests`、`/solution`、`/logs/verifier`、`/logs/agent`、`/logs/artifacts`
  - 模板：
  
    ```dockerfile
    USER root
    RUN mkdir -p /tests /solution /logs/verifier /logs/agent /logs/artifacts \
        && chown -R <runtime-user>:<runtime-group> /tests /solution /logs \
        && chmod -R u+rwX /tests /solution /logs
    USER <runtime-user>
    ```
- **核查方法**：检查 Dockerfile 执行顺序和目录属主；以最终非 root 用户启动新容器，验证初始化及日志写入

### 9. 断网配置：字段统一，独立 Verifier 不遗漏

- **问题**：使用旧字段 allow_internet，或仅给 Agent 环境声明断网而遗漏独立 Verifier
- **明确要求**：

  - 弃用 `allow_internet`
  - task.toml 三个配置节均显式声明：
  
    ```toml
    [environment]
    network_mode = "no-network"
    
    [agent]
    network_mode = "no-network"
    
    [verifier.environment]
    network_mode = "no-network"
    ```
- **核查方法**：扫描旧字段、解析 TOML，核对独立 Verifier 的配置

### 10. workdir：不能只写 Dockerfile，路径格式也有要求

- **明确要求**：

  - 除 Dockerfile 的 WORKDIR 外，task.toml 中 `[environment]` 和 `[verifier.environment]` 均须显式声明 `workdir`
  - 使用符合任务实际目录结构的绝对路径
  - 不得为根目录 `/`
  - 末尾不带 `/`
- **核查方法**：检查两个配置节均有值、格式正确，目录真实存在且运行用户可进入

### 11. artifacts：数组中禁止混用字符串和字典

- **问题**：同一数组内混用字符串和字典结构，导致发布序列化 TypeError
- **明确要求**：

  - 数组内全部为字符串，或全部为 `{source = "..."}` 字典结构
  - 需保留排除规则时统一为字典形式：
  
    ```toml
    artifacts = [
      { source = "/workspace/example/src", exclude = ["*.o", "**/*.o"] },
      { source = "/workspace/example/include" }
    ]
    ```
- **核查方法**：检查 TOML 解析、元素类型一致、发布序列化成功、排除规则生效

### 12. 任务根目录：标准组件限制与 LICENSE 分发位置

- **问题**：许可证放在任务根目录，运行环境打包时可能被遗漏
- **明确要求**：

  - 任务目录顶层仅保留：`instruction.md`、`task.toml`、`README.md`、`environment/`、`solution/`、`tests/`
  - LICENSE 等需随运行环境分发的文件放入 `environment/LICENSE`
- **核查方法**：检查每个任务根目录是否有额外文件；确认最终分发包包含许可证

---

## 五、官方 Rubric 参考

官方 35 条实现 Rubric 详见：

[task-implementation.toml](https://github.com/harbor-framework/terminal-bench/blob/2e29ca91d5f1cb6fb60924bf867acc755565c044/docs/prompts/task-implementation.toml)

> **说明**：Rubric 为参考核对维度，在满足采购要求和反馈问题零复发的基础上进行核查。不影响核心质量的边缘条目可适当放宽。单题 Rubric 质检报告放在 `quality/<题号>/qc_report.md`。