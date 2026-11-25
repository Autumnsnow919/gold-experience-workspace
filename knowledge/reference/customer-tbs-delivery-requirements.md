# Terminal Bench Science 任务数据交付要求（外发版）

## 1. 任务交付格式要求

所有任务须以 Harbor 兼容的可执行任务格式交付，目录结构如下：

```
<task_id>/
├── instruction.md                  # 任务说明与输出要求
├── task.toml                       # Harbor 配置与任务元数据
├── environment/
│   ├── Dockerfile                  # 运行时镜像（除非另有约定）
│   ├── requirements.txt            # 额外依赖
│   └── resources/                  # 数据集/代码/论文等资源
├── solution/                       # 隐藏于解题 Agent
│   ├── solve.sh                    # 参考/Oracle 解入口
│   ├── reference_solution.md       # 专家认可的参考研究成果
│   └── solution_explanation.md     # 参考方法、证据、假设与边界
└── tests/                          # 隐藏于解题 Agent
    ├── test.sh                     # 判分入口
    ├── verifier.*                  # 验证/评分实现
    └── fixtures/                   # 隐藏的期望输出/参考数据
```

solution/ 与 tests/ 目录须交付给评测系统，但对解题 Agent 隐藏。

## 2. 任务难度要求

### 2.1 难度分级

按解题 Agent 的平均通过率分四档。难度须使用 Codex + GPT-5.6 Sol (max) 或 Claude Code + Opus 5 评测，并保留现有通过率定义：

| 难度等级 | 平均 Agent 通过率 | 目标占比 |
|-|-|-|
| Frontier | ≤ 20% | 20–25% |
| Advanced Plus | 20% < 通过率 ≤ 35% | 35–40% |
| Advanced | 35% < 通过率 ≤ 50% | 30–35% |
| Core | 50% < 通过率 ≤ 60% | 5–10% |

### 2.2 整体分布

整体分布应**偏向 Advanced Plus 与 Frontier 任务**。交付任务中**约 90% 的平均 Agent 通过率须 ≤ 50% (pass rate <= 2/4)**。

### 2.3 步数与输出 token 要求

- **~~Output tokens ≥ 65k~~**~~：agent turns ≥ 60–70~~
- **~~Output tokens < 65k~~**~~：agent turns ≥ 100~~
- 成功轨迹的 agent turns ≥ 60