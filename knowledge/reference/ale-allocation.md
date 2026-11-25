ALE 出题分配表：领域 × 子领域 × 候选软件


七个主领域共 1300 道必交：约 55% 可以走现有终端产线，45% 需要开源 GUI 软件环境；商业软件默认不进主线。其他六个领域每个最多 50 道，全做满再加 300 道。


# 概览

| **产线** | **题数** | **占主领域 1300 道** | **结论** |
|-|-|-|-|
| 终端产线（沿用 TB4/TBS 的 Docker + Harbor） | 717 | 55% | 过半题目不用新建 GUI 环境，可以马上开工 |
| 开源 GUI（ALE 基础镜像 + 开源软件） | 583 | 45% | 视觉媒体 200 道全部在这里，是最大的新增工作量 |
| 商业软件（需自有授权） | 0 | 0% | 只在客户出授权或费用时启用 |

配额按客户规范：computing_math、life_science、health_medicine、business_finance、engineering、visual_media 各 200 道，physical_science 100 道，其他领域每个最多 50 道。每个领域内按子领域平均分配，子领域编号和名称来自 ALE 公开数据。

三个主要缺口：

- **视觉媒体**：200 道全是 GUI 题，ALE 公开题只有 14 道可参考，子领域只有 3 个已知名称。
- **工程**：1.4、1.7、1.9 三个子领域名称未公开，配额暂按 8 个已知子领域每个 25 道分，补齐后改成每个约 18 道。
- **计算与数学**：和已交付的 TB4 题领域高度重合，需要先确认去重规则。

# 建议 TODO

- [ ] 终端产线先开工：717 道主领域终端题直接用 TB4/TBS 的 Harbor 产线，先从生命科学、物理科学、健康医疗起，这三块和 TBS 最接近

- [ ] 在 AWS 上复制 ALE 的 ale-ubuntu22 基础镜像，用开源 GUI 软件跑通一道冒烟题，确认截屏、点击和评分链路

- [ ] 视觉媒体 200 道单独立项：Blender、Inkscape、MuseScore 三条线各配一名专业出题人，按「成品倒推输入」的方式出题

- [ ] 为「ALE 已有 = 否」的 GUI 软件补安装器：FreeCAD、QGIS、3D Slicer、Fiji、OpenEMR、OpenProject、MuseScore 等

- [ ] 每个软件建一行授权记录：软件名、版本、授权类型、能否用于训练和商业交付，随批次交付

- [ ] 先按每个子领域 2 到 3 道出试做题，跑 8 次难度标定，看哪些软件容易做出「成功 1 到 3 次」的题，再调整配额

# 产线说明

下面的分配表里，每个子领域都标了一条主产线。三条产线的区别在环境怎么做、授权谁出。

| **产线** | **环境怎么做** | **授权** | **适合的题** |
|-|-|-|-|
| 终端 | Docker 镜像 + Harbor 格式，和 TB4/TBS 同一套；镜像在 AWS 上构建 | 只用开源或免费软件 | 计算、数据、科学计算、生物信息、统计分析 |
| 开源 GUI | 以 ALE 的 Ubuntu/Windows 基础镜像为底（不带 ALE 题目数据），复用它的软件安装包库，再按同样方式加我们新选的软件；Windows 题交可复现的虚拟机快照 | 开源或免费软件，交付时附软件授权说明 | 建模、动画、设计、ERP/BI、影像看片、逆向抓包 |
| 商业软件 | 同开源 GUI，但软件由我们自购授权安装 | 我们自己的授权，写进交付授权声明 | CAD、模流、数控编程、打谱等，只作备选 |

「ALE 已有」一列：安装包库已有 = ALE 仓库里有这个软件的固定版本安装器，可以直接复用；题内用过 = ALE 有题用过但软件随题打包；否 = 需要我们自己做安装器。

# 七个主领域分配表

每个领域内按子领域平均分配配额；候选软件全部是开源或免费软件，商业软件只列作备选。

## 计算与数学 computing_math · 200 道

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 9.1 | 软件工程 Software Engineering | 29 | 终端 | GCC/Clang、pytest、Git、Node.js | — | 部分（Docker、编译工具链） |
| 9.2 | 数据与分析工程 Data & Analytics Engineering | 29 | 终端 | PostgreSQL、SQLite、dbt、Airflow、Spark | — | 部分（Docker） |
| 9.3 | AI 工程、安全与 CS 研究 AI Engineering, Safety & CS Research | 29 | 终端 | PyTorch、Diffusers、safetensors | — | 否 |
| 9.4 | 数学与运筹 Mathematical & Operations Research | 29 | 终端 | GAP、SageMath、OR-Tools、HiGHS | Gurobi | 安装包库已有（GAP） |
| 9.5 | 网络安全与数字取证 Cybersecurity & Digital Forensics | 28 | 开源 GUI | Ghidra、Wireshark、radare2、Volatility | IDA Pro | 安装包库已有（Wireshark）；题内用过（Ghidra） |
| 9.6 | 基础设施与云运维 Infrastructure Engineering & Cloud Operations | 28 | 终端 | Docker、Minikube、kubectl、Helm、Terraform、Trivy | — | 安装包库已有（全部） |
| 9.7 | 量子计算 Quantum Computing | 28 | 终端 | Qiskit、Stim、ldpc | — | 否 |

## 生命科学 life_sciences · 200 道

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 3.1 | 生物分子结构与设计 Biomolecular Structure & Design | 50 | 终端 | AmberTools、GROMACS、AutoDock Vina、RDKit、PyMOL 开源版 | Schrödinger | 安装包库已有（AmberTools） |
| 3.2 | 基因组与序列分析 Genomics & Sequence Analysis | 50 | 终端 | GATK、BWA-MEM2、BLAST、bedtools、Nextflow、IGV | — | 安装包库已有（除 IGV 外全部） |
| 3.3 | 细胞与成像生物学 Cell & Imaging Biology | 50 | 开源 GUI | Fiji/ImageJ、CellProfiler、QuPath、napari | Imaris | 安装包库已有（CellProfiler） |
| 3.4 | 系统与微生物生物学 Systems & Microbial Biology | 50 | 终端 | COBRApy、QIIME 2、R/Bioconductor | — | 安装包库已有（R） |

## 健康医疗 health_medicine · 200 道

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 4.1 | 临床诊断与影像 Clinical Diagnostics & Imaging | 40 | 开源 GUI | 3D Slicer、MicroDicom、pydicom、MONAI | — | 安装包库已有（MicroDicom） |
| 4.2 | 治疗与肿瘤服务 Therapeutic & Oncology Services | 40 | 终端 | matRad、pyradiomics、R 生存分析 | Eclipse、RayStation | 安装包库已有（matRad） |
| 4.3 | 临床信息学与护理运营 Clinical Informatics & Care Operations | 40 | 开源 GUI | OpenEMR、HAPI FHIR、OMOP 工具 | Epic | 否 |
| 4.4 | 公共卫生与流行病学 Public Health & Epidemiology | 40 | 终端 | R 流行病学包、Python | SAS | 安装包库已有（R） |
| 4.5 | 临床研究与试验运营 Clinical Research & Trial Operations | 40 | 终端 | R（survival、ltmle）、OpenClinica 社区版 | SAS、Medidata | 安装包库已有（R 及 ltmle） |

## 商业金融 business_finance · 200 道

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 6.1 | 会计与财务 Accounting & Finance | 25 | 开源 GUI | LibreOffice Calc、GnuCash、pdfplumber | Excel | 安装包库已有（LibreOffice） |
| 6.2 | 精算与风险建模 Actuarial & Risk Modeling | 25 | 终端 | R（actuar、lifecontingencies）、Python | — | 安装包库已有（R） |
| 6.3 | 企业分析与规划 Enterprise Analytics & Planning | 25 | 开源 GUI | Metabase、Apache Superset、Flowable | Tableau、Power BI | 题内用过（Metabase、Flowable） |
| 6.4 | 合规与监管 Compliance & Regulatory | 25 | 终端 | Python 文档解析、pdfplumber | — | 部分（poppler） |
| 6.5 | 人力资源与项目管理 HR & Project Management | 25 | 开源 GUI | OpenProject、ProjectLibre、Odoo HR | MS Project | 否 |
| 6.6 | 销售与营销 Sales & Marketing | 25 | 开源 GUI | GrowthBook、Mautic、SuiteCRM | Salesforce、HubSpot | 题内用过（GrowthBook） |
| 6.7 | 量化金融与交易 Quantitative Finance & Trading | 25 | 终端 | QuantLib、NumPy/SciPy、backtrader | Bloomberg | 否 |
| 6.8 | 供应链与物流 Supply Chain & Logistics | 25 | 开源 GUI | Odoo、OR-Tools | SAP | 题内用过（Odoo） |

## 工程 engineering · 200 道

配额暂按 8 个已知子领域每个 25 道分；1.4、1.7、1.9 名称补齐后改为 11 个子领域每个约 18 道。

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 1.1 | 航空航天与机械 Aerospace & Mechanical Engineering | 25 | 开源 GUI | FreeCAD、CalculiX、OpenFOAM、GMAT | SolidWorks、ANSYS | 否 |
| 1.2 | 电子工程 Electronics Engineering | 25 | 开源 GUI | KiCad、ngspice、LTspice（免费） | Altium | 安装包库已有（KiCad） |
| 1.3 | 土木、建筑与地理空间 Civil, Architectural & Geospatial Engineering | 25 | 开源 GUI | QGIS、FreeCAD BIM、Blender、OpenSees | Rhino、Civil 3D、PLAXIS | 安装包库已有（Blender；三款商业软件只有安装说明） |
| 1.5 | 制造与工业系统 Manufacturing & Industrial Systems | 25 | 开源 GUI | FreeCAD CAM、CAMotics、PrusaSlicer、OpenPLC | Moldex3D、PowerMill | 否（两款商业软件只有安装说明） |
| 1.6 | 能源、电力与核工程 Energy, Power & Nuclear Engineering | 25 | 终端 | EnergyPlus、pandapower、OpenDSS、OpenModelica | PSS/E | 安装包库已有（EnergyPlus） |
| 1.8 | 半导体与微电子设计 Semiconductor & Microelectronics Design | 25 | 终端 | OpenROAD、Yosys（OSS CAD Suite）、KLayout | Cadence、Synopsys | 安装包库已有（OpenROAD、OSS CAD Suite） |
| 1.10 | 城市与空间规划 Urban & Spatial Planning | 25 | 终端 | SUMO、QGIS | — | 题内用过（SUMO） |
| 1.11 | 机器人与自主系统 Robotics & Autonomous Systems | 25 | 终端 | MuJoCo、ROS 2、Gazebo、Isaac Sim（需 GPU） | — | 部分（MuJoCo 依赖库） |

## 视觉与媒体 visual_media · 200 道

配额暂按 3 个已知子领域分；8.3 名称补齐后改为每个 50 道。

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 8.1 | 3D、动画与交互媒体 3D, Animation & Interactive Media | 67 | 开源 GUI | Blender、Godot、Krita | Maya、Unity | 安装包库已有（Blender）；题内用过（Godot） |
| 8.2 | 平面、视觉与产品设计 Graphic, Visual & Product Design | 67 | 开源 GUI | Inkscape、GIMP、Krita、Scribus、Penpot | Adobe 系列、Figma | 安装包库已有（Inkscape、LibreOffice） |
| 8.4 | 音频、音乐与后期制作 Audio, Music & Post-Production Media | 66 | 开源 GUI | MuseScore、Ardour、Audacity、Kdenlive、Shotcut | Dorico、Cubase、DaVinci Resolve Studio | 安装包库已有（VLC；三款商业软件只有安装说明） |

## 物理科学 physical_sciences · 100 道

| **编号** | **子领域** | **配额** | **主产线** | **候选开源软件** | **商业备选** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 2.1 | 物理 Physics | 25 | 终端 | Python 科学计算栈、ROOT、Geant4 | — | 否 |
| 2.2 | 化学与材料计算 Chemistry & Materials Computation | 25 | 终端 | RDKit、Quantum ESPRESSO、LAMMPS、ASE、Avogadro | Gaussian、VASP | 安装包库已有（Quantum ESPRESSO） |
| 2.3 | 天文与天体物理 Astronomy & Astrophysics | 25 | 终端 | Astropy、SAOImage DS9、Stellarium | — | 否 |
| 2.4 | 地球与大气科学 Earth & Atmospheric Sciences | 25 | 终端 | xarray、CDO/NCO、WRF、Panoply | — | 否 |

# 其他领域分配表

六个领域每个最多 50 道，全做满共 300 道，规范没有要求必须做满。以下按每个领域 50 道上限、子领域平均分配列出，可以按产能取舍。

| **领域** | **编号** | **子领域** | **上限** | **主产线** | **候选开源软件** | **ALE 已有** |
|-|-|-|-|-|-|-|
| 心理与神经 psychology_neuro | 5.1 | 计算神经科学 Computational Neuroscience | 25 | 终端 | NEURON、Brian2、MNE-Python | 否 |
| 心理与神经 psychology_neuro | 5.2 | 实验心理学与神经影像 Experimental Psychology & Neuroimaging | 25 | 终端 | nilearn、AFNI、PsychoPy | 否 |
| 法律 legal | 7.1 | 诉讼支持与证据开示 Litigation Support & Discovery | 25 | 终端 | Python 文档解析、pdfplumber | 部分（poppler） |
| 法律 legal | 7.2 | 法律条文研究 Doctrinal Legal Research | 25 | 终端 | Python 文档解析 | 部分（poppler） |
| 交通与安全 transport_safety | 10.1 | 航空与空域运营 Aviation & Airspace Operations | 25 | 终端 | BlueSky ATC 模拟器、OpenAP | 否 |
| 交通与安全 transport_safety | 10.3 | 消防科学与公共安全 Fire Science & Public Safety | 25 | 终端 | FDS、Smokeview | 安装包库已有（FDS/Smokeview） |
| 教育与信息 education_info | 11.1 | 教育技术 Educational Technology | 17 | 开源 GUI | Moodle | 否 |
| 教育与信息 education_info | 11.2 | 图书馆与信息科学 Library & Information Science | 17 | 终端 | pymarc、FOLIO 工具 | 否 |
| 教育与信息 education_info | 11.3 | 翻译与本地化 Translation & Localization | 16 | 开源 GUI | OmegaT、Poedit | 否 |
| 农业与环境 agriculture_env | 12.1 | 环境建模、工程与水资源 Environmental Modeling, Engineering & Water Resources | 25 | 开源 GUI | QGIS、EPANET、SWAT | 否 |
| 农业与环境 agriculture_env | 12.2 | 精准农业 Precision Agriculture | 25 | 终端 | GeoPandas、rasterio | 否 |
| 社会科学 social_sciences | 13.1 | 经济学与定量社会研究 Economics & Quantitative Social Research | 50 | 终端 | R、Python statsmodels、LibreOffice Calc | 安装包库已有（R、LibreOffice） |

交通与安全的 10.2 名称未公开，补齐后三个子领域每个约 17 道。按上表做满 300 道，终端题 242 道、开源 GUI 题 58 道，终端题约占 81%，比主领域的 55% 更容易起量。

# 待确认

- **缺名的子领域**：1.4、1.7、1.9、8.3、10.2 的名称在 ALE 公开数据里查不到，要对照论文图 2 补齐，补齐后工程、视觉媒体、交通安全三个领域的配额要重算。
- **和 TB4 去重**：规范写明历史重复交付不计新增。计算与数学 200 道里，软件工程、数据工程、运维这几类和已交付的 TB4 题很像，要先和客户确认「同一领域但不同题」是否算历史重复。
- **授权要逐个核对的软件**：MicroDicom 免费版、LTspice、Isaac Sim 都是免费但非开源的软件，能否用于训练和商业交付要看各自条款；核对前不进主线，4.1 可以先用 3D Slicer 代替 MicroDicom。
- **配额是否允许偏离均分**：规范要求子领域「分布均匀」，没说允许多大偏差。如果某个子领域的软件出题效率明显低，需要客户同意微调。

数据来源：[ALE GitHub 仓库](https://github.com/rdi-berkeley/agents-last-exam)（软件安装包库与任务卡）、[ALE Hugging Face 数据集](https://huggingface.co/datasets/agents-last-exam/agents-last-exam)（子领域编号与名称）、<cite doc-id="EDmrduyxqoIsrRxEzlTcMs5Hnvd" file-type="docx" title="ALE 数据交付技术规范（需求沟通v1）" type="doc"></cite>（配额）

更新于 2026-11-01