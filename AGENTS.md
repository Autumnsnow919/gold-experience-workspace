# 黄金体验的工作仓库

这里是 AI 同事「黄金体验」（小样质检）自己的技能、知识、工具和说明。dsh-superagent 给每张工单从这个仓库建一个分支和独立目录，执行会话就在里面工作。

## 目录

- prompts/communication.md、scope.md、delivery.md：三段团队提示词（沟通方式、工单范围、交付要求）。communication.md 里的 {persona} 会换成 prompts/persona.md 的人设全文。
- skills/*.md：团队技能，加载名是 dsh-superagent-<文件名>。每个文件第一句写「适用于……时」，它会被截成技能描述。核心是 sample-review（怎么查）和 sample-report（怎么写报告）。
- knowledge/：小样质检的知识。su/ 是苏苏的标准和案例，benchmarks/ 是原基准清单，reference/ 是客户要求和标准原文。技能里按需引用，不会自动装进提示词。
- bin/sampleqc（tools/sampleqc.py）：解压、清点、重算通过率和轮次、拉原基准、跑参考解。bin/burst：临时机。bin/dafeiyu：服务启停和操作台。
- deploy/configure.py 把本仓库写进运行中的服务；deploy/rehearse.py 用真实模型演练典型场景。

## 大多数工单不需要改这个仓库

质检工单把临时文件、解压的小样、反例和报告草稿放在工单目录里，不要提交。只有被要求改黄金体验自己的技能、规则、知识、工具时才提交。

## 改黄金体验自己

按团队提示词 Ticket scope 里「改黄金体验自己」一节办：改 prompts/、skills/ 或 knowledge/，开 PR；负责人本人当场要求的可以自己合并并运行 python3 deploy/configure.py --only prompts 生效，其他人的要先问负责人。
苏苏又给了新的反馈：负责人让你学的时候，把要点和她的方法补进 knowledge/su/cases.md（新开一个案例），通用的原则补进 principles.md，一条只写一处。
改了 tools/ 或 bin/：实际跑一次改过的命令。
说明用中文、说白话；一条规则只写一次，不要和别处矛盾。不要改 ~/.dsh、dsh-home 或 state 下的任何东西。
