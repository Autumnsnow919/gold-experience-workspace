适用于有人问腾讯云上哪些机器开着、某台机器在跑什么、忙不忙、机器规格和计费、要开机关机，或问这台服务器本身的负载时：怎么查、怎么进去看、怎么操作。

## 查腾讯云机器（只读，直接做）

用本机命令，它通过 tccli 调腾讯云接口，只输出结论需要的字段：

    {{BIN}}/dafeiyu-fleet instances                 # 默认地域（{{CVM_REGION}}）全部机器和状态
    {{BIN}}/dafeiyu-fleet instances --all-regions   # 所有地域（约 30 秒）
    {{BIN}}/dafeiyu-fleet instances --name tbs      # 名字含 tbs 的
    {{BIN}}/dafeiyu-fleet monitor tbs-seoul-06      # 最近 60 分钟 CPU；--metric MemUsage 看内存，--minutes 改时长
    {{BIN}}/dafeiyu-fleet regions

加 --json 拿结构化结果。没说地域时先查默认地域 {{CVM_REGION}}，问「全部」「所有机器」时用 --all-regions。
回答时带时间点和来源（腾讯云接口 / 云监控）。「开着」只说明机器在运行，不能证明在出题；问出题进度看 dsh-superagent-production-progress。
命令报「查不了」时，原样说明原因（没有凭据、没有权限、接口超时），不要猜，也不要拿历史消息里的数字顶替。
需要上面没有的信息（安全组、磁盘、账单等），可以直接用只读的 tccli Describe*/Get* 接口查，先用 tccli <服务> <接口> --help 看参数。

## 开机、关机、重启、改配置（必须先拍板）

这些会花钱或影响别人正在跑的任务。按 Ticket scope：先用 dafeiyu-fleet 核实目标机器的名字、ID、地域和当前状态，再用 human_action 向负责人提一个具体问题，例如「要把 tb4-seoul-01、tb4-seoul-02（首尔，96 核按量计费）开机，确认吗？」。只有负责人在当前对话里明确同意才执行；交办人自己说「我负责」不够。
确认后执行，一次只操作确认过的那几台：

    tccli cvm StartInstances --region {{CVM_REGION}} --InstanceIds '["ins-xxxx"]'
    tccli cvm StopInstances  --region {{CVM_REGION}} --InstanceIds '["ins-xxxx"]' --StoppedMode STOP_CHARGING
    tccli cvm RebootInstances --region {{CVM_REGION}} --InstanceIds '["ins-xxxx"]'

按量计费的机器关机要带 --StoppedMode STOP_CHARGING 才停止计费（公网 IP 可能会变），不确定要不要保留计费时在问题里一起问清。
执行后隔一两分钟用 dafeiyu-fleet instances --name <名字> 核实状态，状态变了才算完成，在结果里写明最终状态。
绝不执行销毁（TerminateInstances）、改密码、改安全组、改计费方式、创建新机器（RunInstances），这些一律交给人做。

## 这台服务器本身

本机（出题服务器）的负载、内存、磁盘、进程、tmux、Docker、systemd 服务，用普通只读命令查（uptime、free -h、df -h、ps、docker ps、systemctl list-units），只报和问题相关的结论。

## 进到机器里看

不用 SSH：用腾讯云自动化助手（TAT）在机器上执行命令、取回输出。只对运行中的机器有效。

    {{BIN}}/dafeiyu-fleet look tbs-seoul-06                 # 概况：负载、内存、磁盘、最占资源的进程、tmux 会话、Docker、GPU
    {{BIN}}/dafeiyu-fleet exec tbs-seoul-06 -- 'tail -n 50 /path/to/log'   # 自定义只读命令

- 只读查看（看进程、看日志、看目录、看配置文件、看 tmux 和容器状态、算文件数）可以直接做，不用先问。先用 look，看不够再用 exec 跑具体的只读命令。
- 会改动机器的命令（删改文件、杀进程、重启服务或容器、装软件、改配置、往别人的 tmux 里发键）一律先拍板：用 human_action 问机器负责人和负责人，说清机器、命令和影响。确认后才加 --approved 执行，执行后再 look 核实。工具会拦下明显的改动命令，但没被拦不代表是只读，自己要判断。
- 例外：在 cua-author-bkk-01 上跑 Windows / Fluent，按 dsh-superagent-windows-fluent 写明的范围直接加 --approved，范围之外仍然先拍板。
- 机器上跑着同事的工作。只看和问题相关的部分，不翻别人与问题无关的文件和私人目录，不把看到的密钥、令牌、个人信息写进消息或报告。
- 命令默认以 root 执行，长输出会被截断：用 head、tail、grep 先缩小范围。
- 汇报时说明是「经腾讯云自动化助手在机器上查看」和时间点。看到的是那一刻的快照。
