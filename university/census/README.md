# 本科人数与教学人员的统计核对

本目录给出机构统计和两个校方细分样本。统计截点、人员范围、学年各自独立。**这些人数不能充当有选课需求的本科生分母 N，也不能直接生成教师工时、席位或班次。** 真实整校排课的输入仍需另行核实。

## 快速验证

在仓库根目录运行，Python 3.10 以上。离线验证只需要标准库。

~~~sh
python -m university.census verify
python -m unittest university.census.test_census university.census.test_campus
~~~

verify 核对学校、交叉表、来源清单、汇总和规范化 JSON 的 SHA-256，并重算两个校方样本。当前 IPEDS 快照有 41 个报告单位，2,521 项平衡关系完整且相等，677 项因部分数据缺失而无法完整核对。各校还有下述单独列示的口径问题。校数取自映射清单，程序按域名关联，不依赖名次或旧样本序号。

如需从公开原始资料重算，使用以下命令。原包只进入本地缓存，勿提交。

~~~sh
python -m university.census fetch --cache tmp/census
python -m university.census replay --cache tmp/census
python -m university.census rebuild --cache tmp/census --output tmp/census/rebuilt
python -m university.census.mit
~~~

fetch 获取 [NCES 完整文件目录](https://nces.ed.gov/ipeds/datacenter/DataFiles.aspx?year=2024&surveyNumber=-1)的 10 个数据包及 10 个数据字典包，共 13,635,825 字节。逐包验证，流式读取指定成员，未解压到文件系统。replay 重新提取并同发布版逐项比较。rebuild 生成独立的 IPEDS 派生输出，读取版本库中的来源、域名映射和校方旁证。若 NCES 将最终版加入压缩包，程序仅接受**锁定文件名和原始成员哈希均匹配**的旧成员，并报告外层包变更。若官方替换了成员，请保留原快照另立版本，不应直接改哈希。MIT 复核使用 tmp/census 中的缓存，首次运行会访问 9 张校方公开表。动态页面切换学年时需核对该年归档地址。

仅从 Georgia Tech 原始 PDF **重新提取**时另需 PyMuPDF，在独立环境验证使用 1.28.2。

~~~sh
python -m pip install PyMuPDF==1.28.2
python -m university.census.gatech
~~~

## 统计来源与文件

来源为 U.S. Department of Education, National Center for Education Statistics, Integrated Postsecondary Education Data System (IPEDS), 2024–25 collection。以 2026-12-20 UTC 查到的 [IPEDS 发布安排](https://nces.ed.gov/IPEDS/survey-components/data-release-schedule)和完整文件目录为准，选取两组件均有公开文件的 2024 年秋季暂定版。2025–26 采集周期的秋季批次发布不等于相同年份的秋季在读和用工组件已经发布。参见 [NCES 数据发布与使用说明](https://nces.ed.gov/ipeds/resource/download/IPEDS_DataReleaseProcedures.pdf)。本目录只含聚合数值、事实标识及转换程序，无原始网页、表册、师生名单或联系信息。

| 文件 | 层次与用途 |
| --- | --- |
| [crosswalk.json](crosswalk.json) | school_id → UNITID，逐一固定 HD2024 的 INSTNM、STABBR 和 WEBADDR 主机名，以及需特别区分的报告单位 |
| [sources.json](sources.json) | 组件名、发布版、日期、官方表与字典下载地址、包和成员哈希 |
| [dictionary.json](dictionary.json) | 输出字段对应的原表、筛选字段、代码、列名、来源标志和单位 |
| [institutions.json](institutions.json) | 每个报告单位一行，含在读人数、入学状态、全日制与非全日制、远程教育、教学人员、职级、研究生助理及官方当量 |
| [field_counts.json](field_counts.json) | 学校 × 本科 CIP 大类 × 攻读学位或证书情况、入学状态、全日制与非全日制 |
| [rank_counts.json](rank_counts.json) | 学校 × 全职教学人员的 faculty 与 tenure 状态 × 学术职级 |
| [controls.json](controls.json) | 原表补充比对值、主表和比对值的缺失原因、FLAGS2024 填报状态 |
| [reconciliation.json](reconciliation.json) | 每校完整及缺失分项的比对、缺失大类、需复核的填报组件和冲突 |
| [integrity.json](integrity.json) | 不含本文件的 JSON 规范化哈希，用于发现误改，不能代替核查来源 |
| [mit_enrollment.json](mit_enrollment.json)、[gatech.json](gatech.json) | 单独保留校方口径，按校方学年和表头组织 |

例如，查某校全职教授数，先按域名取 UNITID，再读 dictionary.json 的 institution.professors，定位 S2024_SIS 中 FACSTAT=0 行的 SISPROF 及 XSISPROF。查工程类转入人数取 EF2024CP 中 CIPCODE=14.0000、EFCIPLEV=219 的 EFTOTLT。具体来源地址由 sources.json 的 files 按表名查得。

### 机构与学生

- 只读取对应 UNITID 的报告范围。HD 的城市表明登记地，不能据此推断所有人在同一校区。学校域名 wustl.edu 沿用基线，官方 HD2024 的主机为 washu.edu。Emory 与 Oxford College、UF 与 UF Online、Cornell 与 Weill Medical、Columbia 与 Barnard 和 Teachers College 等分别报告的单位未合并。各校 scope 记载明确排除示例；不能将所列排除项视作全部附属机构清单。FLAGS 的 PRCH_EF 和 PRCH_HR 在本次名单均为 -2，未发现这两组件的父子代报标志。
- 按 [四年制 Fall Enrollment 填报说明，第 1、33、43 页](https://nces.ed.gov/ipeds/use-the-data/download-survey-material/2024/fall%20enrollment/package_6_74.pdf)使用校定秋季报告日或 2024-10-15。students_total 为本科与研究生合计。DRVEF2024 给出人数，EF2024A 对照相同层次，二者同源。学生 FTE 直接保留 DRVEF2024.FTE，部分时间就读者的当量按官方制度和层次折算。学位或证书生按首次入学、转入、续读分列。首次入学不代表全部一年级，非学位生不等同未定专业。没有用录取、毕业、12 个月累计人数或课程登记人次替代秋季人数。
- EF2024CP 只取本科具有独立层次的六类。教育 25、工程 39、生物与生命科学 41、数学 41、物理科学 41、商科和管理 31，共 218 个校与大类的有值组合，另 28 个没有本科总数行。法律、牙医、医学的首个专业学位代码不按本科归类。字段选择由 EFCIPLEV 后两位区别统计层次。多个大类允许重复，一个人可被多次登记，未申报或其他专业可能没有分组。没有将它们相加或用学校人数减去它们估计未定专业，也没有把大类等同学校的学院或专业。FLAGS2024 的 PTACIPEF 对名单全为 -2，保留该标志并以实际表中存在且标志为 R 的记录作观察值，不宣称分项完整。
- 对所有纳入的带 X 标志的非空单元，程序要求 R（Reported）。无对应行标为 absent，有行但标志 A 为不适用，均保持 null。直接发布的零保留，例如 Caltech 的 DRVEF2024.EFUGPT=0，即使 EF2024A 没有 42 行。group 表中 null 代表没有对应行。当前派生表没有逐格 X 标志。插补、隐含零或其他新标志会停止提取，需重新核查。平衡校验只有全部分项已知才计通过，已知分项超过总数会报错。
- **Duke 待复核**。198419 的商科大类 52.0000 转入行 EFCIPLEV=619 为 116，而 EF2024A 的 EFALEVEL=19 和 DRVEF2024.EFUGTRN 都为 52。两张原始表单元均标 R。记录完整保留，reconciliation.json 将该大类标记为使用前需复核。不得自动缩放或作为已核实的需求权重。

### 人员、职级和当量

- 按 [Human Resources 调查说明，第 1 页及 Part A](https://nces.ed.gov/ipeds/use-the-data/download-survey-material/2024/human%20resources/package_1_43.pdf)取 2024-11-01 薪资名册的职业分类。instructional_total 包含以教学为主、教学兼研究或公共服务两类。医疗与非医疗来源、全职与兼职来源为不同切分，不可叠加；非医学院人数也不能视为实际教授本科的人员。人员在该调查表按主要岗位归类一次，无法由此推断跨聘或实际承担课时。
- S2024_OC 的教学人员全职与兼职人数同 EAP2024 比对。官方 DRVHR2024.SFTEINST 等于 EAPCAT=21000 的 EAPFT 加 EAPPT 的三分之一，核对到两位小数。FTE 不代表实际本科工作量。S2024_SIS 的教授、副教授、助理教授、Instructor、Lecturer、无学术职级仅涵盖全职教学人员，包含没有 faculty 身份的全职教学人员。FACSTAT=0 包含 10 与 50，10 包含 20、30、40，不得跨层相加。缺行不补零。
- teaching_assistants 只包括 S2024_OC 的 4410 类研究生教学助理，排除研究及其他助理。CMU、Emory、Penn 的 4410 行未见，三校留空。MIT 的 FLAGS2024.STAT_HR=2、IMP_HR=1 表明部分回应及沿用过往数据插补。选中的有逐格标志的实数均标 R，组件警告仍然保留，不把全表描述成完全直接上报。

## 校方细分样本

### MIT

[主表](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year)、[第二专业](https://registrar.mit.edu/stats-reports/double-major)、[主副专业汇总](https://registrar.mit.edu/stats-reports/majors-count)按每个秋季分别读取，精确历史链接与规范化第一张表的哈希保存在每条记录的 sources。source_row 按 HTML tr 从 1 起算，含表头。只取主表第一张表有本科数字的专业。Non-Institute、脚注排除的海外学生不并入。主表联合专业副列及第二专业的同类重复列按星号识别，核实人数和学年分布后记入 duplicate_rows。另一张合计表的联合专业按校方各计一半的方式相加，独立比对两个专业登记列。交叉表的 XXIV 与另表的 XXIV-1、XXIV-2 只在课程族合计处比对，不分摊年级。未出现课程不代表专业取消。破折号转 null，仅核对所列数字和总计是否一致。

| 秋季 | 本科总人数 | 一年级单列 | 未选专业二年级 | 第五年 | 第二专业登记 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | 4,535 | 1,099 | 9 | 100 | 379 |
| 2025 | 4,561 | 1,155 | 10 | 115 | 400 |
| 2026 | 4,466 | 1,131 | 6 | 88 | 379 |

未选专业二年级已经包含在二年级合计。2024 年与 IPEDS 本科、研究生及全校数一致，但主表的 First Year 1,099 与 IPEDS First-time 1,098 含义不同。2026 年主表有 48 个带人数的本科专业代码，第二专业有 42 个，不能将第二专业登记视为额外学生。没有公布一、二专业之间的逐人配对关系。

### Georgia Tech

[2024 Fact Book](https://irp.gatech.edu/sites/default/files/FactBook/2024_FactBook_Final-Rev2.pdf) 和 [2025 Fact Book](https://irp.gatech.edu/sites/default/files/FactBook/2025_FactBook_Final.pdf) 的源哈希及 PDF 页码写在 gatech.json。按 PDF 页 11、13 取本科按年级和学院的最末秋季总计列，年级按已获学分划分（0–29、30–59、60–89、90 以上），另列 Dual Enrollment 与 Special Undergraduate。第 42 页按部门行尾部总计取校方定义的 Faculty，部门列中含学院直属单位，其他学术单位仅给总计。第 43 页只取 Tenured/Tenure-Track 按学院与职级的交叉表，空格不填零。对应印刷页 8、10、39、40。各口径分开给出，不能由学院数推算具体专业授课人数。

| 秋季 | 本科 | 研究生 | 全校 | Faculty | Tenured/Tenure-Track |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | 20,592 | 32,771 | 53,363 | 1,436 | 1,000 |
| 2025 | 21,028 | 35,687 | 56,715 | 1,466 | 1,003 |

2024 年 IPEDS 本科 20,591、研究生 32,772，两类各差 1 人，两边总数相同。差异原因未证实，各自保留。校方 Faculty 定义与 IPEDS 职业分类不同。2025 年的 42 个组织行包括合办单位，并非 42 个可独立分配工时的教师池。

## 不能从上述表中获得的量

校级人数、学科登记、学年分布可用于检验同口径仿真边际。真实的专业与年级全交叉、课程共选分布、资格、学期开课、教学工作量、教师跨聘和共同授课可用时段仍须由校方提供去标识的独立依据。真实需求未核实的学校保留“尚无法验证”。本模块不进行个人匹配，不推断兼职教师负荷，不分配班级，也不据此计算真实全校 95%。
