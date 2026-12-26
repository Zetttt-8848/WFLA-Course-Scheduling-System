# Harvard College 本科专业、历史人数与跨校替代

**2026–27 学年手册覆盖 50/50 个目录专业，另有一章 Special Concentrations。** 逐章查阅[校方 Fields of Concentration](https://handbook.college.harvard.edu/sites/g/files/omnuum5551/files/2026-07/Fields%20of%20Concentration%202026-27_0.pdf)正文第 5–283 页，未把第 284 页起的 secondary fields 作为主专业。只计专业证据及具名课程清单。年级角色、截止时间与选项不能拼成培养样表。

## 对照及边界

- [校方本科教育办公室](https://oue.fas.harvard.edu/academics/concentrations/)列出 50 个专业。44 个名称与本库目录相同，另有 6 个按 [sources.py](sources.py) 映射，包括单复数、缩写和改名。[HEB 院系页](https://heb.fas.harvard.edu/undergraduate-program)对应 Human Biology, Behavior, and Evolution。[Slavic 院系](https://slavic.fas.harvard.edu/pages/academics)和[基本要求](https://slavic.fas.harvard.edu/pages/basic-requirements)补充名称变化。保留目录原文及手册章名，未扩充主 ID。Electrical Engineering 的目录显示 B.A. B.S.，本批只有第 87 页 S.B. 要求。Engineering Sciences 在同一 ID 下分 A.B. 和 S.B.，第 90 页 A.B. 概览 14–16 门，第 92 页要求标题 14 门，均保留。
- [routes.csv](routes.csv)记录 181 个课程数条目，其中 175 个有印刷学分，41 个为联合方向。条件可能重叠。按页、方向和规则类型读取。减号为闭区间，竖线为离散备选。不得把概览、基础、荣誉或联合方向相加。第 213 页 Neuroscience 联合主方为 14–16 门和 56 学分，第 219 页 Philosophy 联合主方为 8 门和 36 学分。保留印刷数值，不换算。
- [course_groups.csv](course_groups.csv)抽取 239 个具名课程组，含 65 个多选项组、262 个不同标准化标签。每章均有至少两个标签，涵盖基础、选项、研讨及论文。数字范围、同意替代和高阶选项未穷举。加号连接同一备选内的课程，竖线分隔备选，select 选取备选个数。重复出现不代表重复修读。eligible 只给范围示例。所列课程组依 scope 分支使用，不能统统作为必修。
- 183 组有年级语境，涉及 37 个目录 ID。tutorial 是校方年级角色，listed 来自该条课程表述，typical 为通常安排，optional 为可选，permitted 表示可以选择，advised 是建议，deadline 和 advised_by 分别为最迟和建议最迟。年份数组含多个元素表示备选。first 只指第一学期，不推导秋季。terms 是条款明确的时长，空值未展开。HIST 99A/B、HAA 98 系列等按共享前缀拆开，第 246 页用印刷语种名展开 99A 和 99B。标签保持课程手册口径，未验证为注册系统标识。
- [2026–27 Student Handbook](https://handbook.college.harvard.edu/sites/g/files/omnuum5551/files/2026-11/2026-2027%20Harvard%20College%20Student%20Handbook.pdf)按文件正文封面定年，搜索标题可能显示旧年份。按 Joint Concentrations、Double Concentrations、Simultaneous Enrollment 和 Cross-Registration 各节编码。通常适用计划获批学年的要求。双专业与联合专业不可并用。双专业有 8 学分共享上限，S.B. 不可选双专业。联合需两方认可，论文跨学科。联合的限制不能从历史人数反推。课程时段冲突检查须含讨论班及实验班，例外须另核资格。局部 policy_holds 函数只报明确冲突，不判断批准。

## 历史人数

[tables.jsonl](tables.jsonl)每行一章。first、last、statistics 及每条 series 首项均是印刷页，PDF 阅读器页码加一。各列按 2016–17 至 2025–26 学年排序，通常标截至 2025 年 12 月。按原印刷标签依次保留专业本身、专业加另一领域、另一领域加该专业，无法分辨具体另一专业、联合与双专业构成、个人修课或不同年份间的同一人。

共 144 个数值序列、1,434 个已见数值。51 章 × 3 类 × 10 年共 1,530 个可能单元。Applied Math、Economics 及 Special 各只列首行，缺 60 格。新设 ENCE 明列 30 格 N/A。Environmental Science and Engineering 自 2018–19 起列 8 年，较早 6 格缺失。均以 null 及原因表示，表中零保留。TDM 第三条见下一页。2025–26 三列分别求和为 5,582、396、396，第一列剔除目录外 Special 后为 5,572。三数不相加，不用作排课需求。两种加号方向在 2017–18 至 2020–21 学年差额分别为 +8、+4、−4、−3。原表未据此调整。[逐年汇总](coverage.json)包含每列有效行数。

## MIT 关联

[Harvard FAS](https://registrar.fas.harvard.edu/cross-registration-mit)和[MIT 注册处](https://registrar.mit.edu/registration-academics/registration-information/cross-registration/harvard/instructions-harvard)说明跨校流程。Harvard College 学生同时遵守两校较早截止日，向 MIT 申请授课教师批准。每学期至少一门 4 学分 FAS 课。算入专业需院系签署，通常在当学期第五个周一前提交，尚未申报专业的学生可追溯申请。上述规则只针对 Harvard 到 MIT。MIT 页所示 2027 春开放日期不用于回推 2026 秋申请日期。

9 章涉及 MIT 跨校程序或课程认可。Statistics 第 273–274 页有 6 个不同 MIT 课号。[MIT 本科目录](../../requirements/README.md)严格同号命中 4 个。[2026 秋时段](../../../observations/README.md)命中 6.1000、6.1010，保留原组件和时长推定标记。6.1020 和 15.4371 只有春季目录记录。6.390 和 6.790 不自动补零。6.390 在第 273、274 页对应不同 Harvard 标签，一并保留。该关联不会推导席位、跨校学分换算、先修通过或可注册性。

## 核验与接口

2026-12-26 使用公开检索索引中的校方 PDF 结构化页码和文本，按照目录边界及原列标题转录、核对。按章再次匹配 51 个表头、各学年和所有数字序列，核对跨页尾数。未取得文件字节，source_sha256 为空。输入摘要只校验本库提取结果。CSV 及 JSONL 为复算输入，不提交校方原件或成段文本。可选 recheck 用 PyMuPDF 读取自行取得的同版文件，尝试两种文本顺序匹配年度、日期与数字，失败项要求人工检查。该工具仅经合成片段测试，未对本地完整原件跑过，亦不核验教学规则语义。

```powershell
python -B -m university.catalogs.pathways.harvard.records
python -B -m unittest university.catalogs.pathways.harvard.test_harvard
python -B -m university.catalogs.pathways.harvard.records --name Statistics
python -B -m university.catalogs.pathways.harvard.records --mit
python -B -m university.catalogs.pathways.harvard.records --out tmp/catalogs/fields-replay.json
```

`records.programs()` 含所有章节及页码来源，取主目录须筛选 program_id 非空。`rule_sets()` 按课程组输出，`enrollment_series()` 含缺项，`policies.mit_options()` 关联目录及秋季时段，`progress_rows()` 仅作独立进度证据。可选 `python -B -m university.catalogs.pathways.harvard.recheck PATH_TO_PDF` 全程离线。
