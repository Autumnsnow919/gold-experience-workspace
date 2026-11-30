适用于小样要在 Windows 或 ANSYS Fluent 上实跑时（「本机没有 Windows / Fluent」、判分入口只支持 Windows、要补 Fluent 的 Oracle 或基线轨迹）：去哪台机器、怎么进、先查什么、能动什么、哪些要问负责人。

## 去哪台机器

cua-author-bkk-01（ins-2z3xsin0，ap-bangkok）。子谦 2026-11-30 定：黄金体验可以用 tccli 找到它，进去跑 Windows / Fluent 的 rollout。报告里不要再只写「本机没有 Windows 和 Fluent」，先按下面查这台机器。

它是 Debian 物理机（96 核、384 GB，有 KVM），Windows 跑在它里面的虚拟机里，不是机器本身。这台机器是 CUA 出题机，同事也在用。

    {{BIN}}/dafeiyu-fleet instances --region ap-bangkok --name cua-author-bkk-01
    {{BIN}}/dafeiyu-fleet look ins-2z3xsin0 --region ap-bangkok
    {{BIN}}/dafeiyu-fleet exec ins-2z3xsin0 --region ap-bangkok --user cua -- '<只读命令>'

一律用 --user cua，不用默认的 root，也不用 sudo。机器上的说明在 /data/cua/src/README.md 和 /data/cua/src/cua-authoring-handoff/04-environment.md，动手前先读。

## 先查能不能跑（只读，每次都重新查）

下面是 2026-11-30 15:50 的快照，会变，以当时查到的为准：
- Windows：有 ALE 的 Windows 10 基础镜像 /data/cua/images/ale/images/ale-win10-v1.1.qcow2，没有虚拟机在跑。
- Fluent：没有看到装好的。/data/cua/ansys/ANSYS.2025.R2.exe 正由同事上传，没传完；11-28 之后没有新的虚拟机磁盘。基础镜像里面没有打开看过。
- 传文件：黄金体验到这台机器的 SSH（22 端口）不通，只有 TAT 命令通道，传不了大题包。

逐项核对，结果写进报告：
1. 有没有人在用：进程、容器、虚拟机、剩余内存和磁盘。
2. 有没有装好 Fluent 的 Windows 虚拟机或磁盘，版本和题包要求的一致（脉动突扩题要 2025 R2）。
3. Fluent 有没有有效许可，能不能正常启动求解。
4. 题包要的核数、内存、时限、断网和 Python 依赖是否满足（脉动突扩题是 12 核、32 GB、6 小时、断网，要 pywin32）。
5. 题包能不能传过去，和本机的 SHA-256 一致。

有一项不满足就不开跑，写清缺哪一项，其余能做的照做。

## 可以直接做（已授权，写操作加 --approved）

- 在 /data/cua/goldexp/<工单号>/ 下建自己的目录，所有文件都放这里，权限 700。
- 以基础镜像为只读底盘，在自己目录里建增量磁盘（qcow2 backing file），开名字以 goldexp- 开头的虚拟机或容器跑 Oracle、NOP 和 rollout。绝不直接启动或写入基础镜像、别人的磁盘。
- 停掉、删除自己建的虚拟机、容器和目录。删之前先把结果拉回并核对。
- 开跑前再查一次占用，给同事留余量：自己合计不超过 48 核、192 GB。同事的任务起来了就减并发。
- TAT 命令有时限，长任务放后台跑（tmux 会话名以 goldexp- 开头），日志写到自己的目录，每隔 5 到 10 分钟看一次。

顺序：先跑 Oracle 和 NOP，再每个模型跑 1 次确认链路，最后补满客户要的次数。次数、模型、记账按 dsh-superagent-burst-servers「基线模型试跑」。VM 崩溃、许可掉线、TAT 中断算环境故障，单列，不算模型失败。

## 不能做

- 不用来源或许可不明的 Fluent：不运行 /data/cua/ansys 下的安装程序（其中「安装包及安装教程.exe」只有 2.8 MB，来源没有核实），不用破解、注册机，不绕过许可检查。
- 不用这台机器上别人的密钥、账号和许可文件，不打开 configs 里的凭据。
- 不把 rollout.env 或任何密钥放上这台机器，也不写进 TAT 命令（命令内容会留在腾讯云的执行记录里）。这是多人共用的机器，不是临时机；负责人明确同意存放位置和传输方式之后才行。
- 不关机、不重启、不改配置、不改安全组和 SSH、不在宿主机上装软件、不用 sudo。
- 不动自己目录以外的任何文件、镜像、进程和容器，不碰同事正在上传的文件。

## 要问负责人的

只问查完仍然缺、而且只有人能给的东西，一次问全：有正版许可的 Fluent 在哪（或许可服务器怎么连）、题包怎么传过去、模型密钥怎么放。已经定了的不重复问。等答复时，不依赖它们的部分照做。
