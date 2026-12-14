# 工单记录：MorrowLab HLE-Diamond 7 题 V2 小样质检（2026-12-14）

交办人：王天赐。原话题：飞书群 oc_b09d59b47d824d73a4be0e0807137ae1 的 MorrowLab_Samples_HLE-Diamond_7_V2_20261214.zip 消息话题。验收文档：飞书 SOW「【内】阿里-HLE-Diamond 交付执行群 SOW」（docx Huf7dMuJKonMm1xvRvQciueinMc）。质检报告：飞书文档 Cr6FdDKXHow5RPxlDe2cl5HEnYS。

## 结论

中等，改完再发。按包内记录重数，SOW 的难度卡位 7 题都满足；7 题答案我独立重算过，全部一致。必须改 6 条：没有 Agent 质检证据（M1）、作答记录被批量替换专有名词并留残留（M2）、补测没有全部尝试清单和逐条参数（M3）、配置说明写了换模型的内部信息（M4）、解析引用包里没有的文件（M5）、缺 SHA256SUMS（M6）。102 与 104、103 与 105 同族，7 题实为 5 个题族。

## 怎么核的（可复现）

1. 解压：`sampleqc unpack`。清点：`sampleqc inventory`。
2. 记录核对：`python3 tools/sampleqc_hle/hle_audit.py <包目录>`。结果：每题 24 条主测、6 道图题各 6 条盲测；合计千问4 11/56、GPT 31/56、Neon 54/56，盲测 0/36；整数题按末行 Answer 重判，0 处与 correct 不一致。
3. 随包 verify.py：7 份除 SPEC 一行外逐字节相同；在副本里把一条答错的记录改成正确、或把一条作答清空，重算指纹后仍 PASS。所以它不能当质检，只能当自洽校验。
4. 答案独立重算：101 枚举 2^16 种自旋（先键能、后磁化），102/104 枚举全部定向并筛掉有环的，103/105 用完美匹配计数和二分图邻接块行列式两种方法，001 逐段读谱并用补集法，002 把 verify.py 的公式在 n=4、5、6 上与暴力枚举对照（2、18、369）。全部与标准答案一致。
5. 版本对照：下载 12-11 的 V1 两题包（MorrowLab_Samples_HLE-Diamond_2_V1_20261211.zip）。V1 的 task.json 里没有跑测记录；A10-04 即现在的 102，题面从 Bayesian/Markov 改成 directed probabilistic/d-separation，26 条边和答案 598 不变；V1 的 notes.md 写的是 Meek 规则，V2 里全部换成 compelled-edge。

## 数据出处

- 包文件清单和 sha256：`package_manifest.json`（压缩包 sha256 85aef9915fb1fc4316c39dc423dc132cae44440195df2182bd28c598fc8b4894）。
- 全部数字来自包内 task.json 的 screening / blind_screening，截至收到包的时间（2026-12-14 16:26 群里发送），没有补跑。
- HLE 官方口径来自 arXiv 2501.14249 正文，本次直接下载 PDF 阅读；HLE 公开集要登录，未能逐题查重。
