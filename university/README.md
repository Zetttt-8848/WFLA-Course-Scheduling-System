# 美国大学本科排课研究

[恢复记录、实验版本与未解决问题](../RESTART.md)。正式全校验收尚无法验证。

无需本地安装即可在 GitHub 阅读两个案例。[Berkeley 取消讨论班](../showcase/README.md)对照学生的课表与负荷，[Illinois 整栋楼停用](../showcase/illinois.md)追踪每个教学时段的房间、原有占用和备选方案。前者为模拟学生，后者只统计房间时间。

本地交互入口见[大学排课工作台](web/README.md)。在仓库根目录安装 `requirements.txt`，执行 `python -m university.web --open`。默认打开 Rice 公开时刻结合模拟需求的局部试验。可切换到院校规则仿真或导入已脱敏的本机资料。

可复核数据入口包括[首批课表证据索引](policies/EVIDENCE_INDEX.md)、[专业关联](catalogs/pathways/combined/README.md)、[工程届别](catalogs/pathways/engineering/README.md)、[跨校与实习](catalogs/pathways/transitions/README.md)、[师生交叉统计](census/faculty_detail/extension/cross_report.md)。[原排课和仿真对照](hybrid/README.md)、[逐校应急试验](trials/README.md)、[人数规模与额外预算](scale/README.md)均保留对应的失败记录。

[逐项专业对账](catalogs/pathways/reach4/README.md)含 41 校的来源和缺口。对 4,332 条目录记录，3,189 条有关联资料，379 条能在同一份示例中定位四年的明确课号。可运行 `python -m university.catalogs.pathways.reach4.coverage --deep`。保留[前一版](catalogs/pathways/reach3/README.md)。另见 [USC 工程样表](catalogs/pathways/viterbi/README.md)与 [Emory NBB 秋季班次](policies/EMORY.md)。

[USC 秋季项目索引](policies/USC_CAMPUS.md)核对了全部 244 个学院与项目组合。保留[首批 19 项](policies/USC.md)与另 200 个有班项目，25 个明确暂无开课。9,630 个不同班号中有 7,220 个时刻齐全，4,578 个同时有本科号段。地点需登录，跨列、保留与班额仍需核对。可用 `python -m university.policies.evidence_union --edition campus --check --xlsx output/research/section-union-campus.xlsx` 导出 41 所学校的主参考和全部 94 组来源。另见[Brown 两种课程口径间的分母差异](census/faculty_detail/extension/brown_overlap.md)。

运行 `python -m university.directory` 生成 program-coverage.xlsx 和 program-coverage.jsonl。按专业 ID 检索培养证据，逐校回查目录、师生、主班和缺失项。在工作台的「院校证据」也能搜索并打开原始材料。该版合并了 [Illinois Grainger](catalogs/pathways/grainger/README.md)、[Wharton 方向](catalogs/pathways/wharton/README.md)与 [Emory College](catalogs/pathways/emory/README.md)。另见 [USC 入学和专业边际](census/faculty_detail/extension/usc.md)与[四门课的教室、考核及实际使用限制](policies/USC_CASES.md)。

[班量与修课工作簿](census/faculty_detail/extension/course_report.md)用 `python -m university.census.faculty_detail.extension.course_report` 生成。每校取可核主班规模七档的最新一份年表。38 校为 2025 秋，2 校为 2024 秋，Johns Hopkins 为 2022 秋。同年附属班资料有 31 校完整。分档反映已上课班级的规模，推不出可开班师资、教室上限或现有余座。

联合排课入口、校历与批次数据见 [campus](campus/README.md)、[policies](policies/README.md)、[census](census/README.md)。[正式验收规则](campus/PROTOCOL.md)单独冻结。整校真实需求、教师可用量和教室资源不完整，**真实全校结果尚无法验证**。运行 `python -m university.inventory` 生成可筛选的统计表，`python -m university.progress --check` 复核同一份[进度表](ledger_data/README.md)。

[全年本科修读学分](census/faculty_detail/extension/e12.md)与秋季在册数分别统计。另见 [UC Davis、Johns Hopkins 与 UNC 院系秋季表](policies/TERM_TABLES.md)。原表的班额、剩余数量与开放注册状态有时互相矛盾，必须先核对资格和开放状态。

用 `python -m university.census.faculty_detail.extension.load_report` 生成[年度、入学与共选统计](census/faculty_detail/extension/load_report.md)。Michigan 的同季实验人数只适用于过去的六个秋季，另一个匿名论文样本不计入目标学校。另见 [Wharton 九系课表](catalogs/pathways/wharton_sections/README.md)，原表缺失的 AM/PM 只有另表明确吻合时才标为确证。

[Wharton 本科共同要求及方向](catalogs/pathways/wharton/README.md)与九系班次按学期和课号精确对照，共用样表只计一份。另见 [MIT 历史课堂人数和教学分工](census/faculty_detail/extension/mit_ocw.md)，分开记录每名学生的周课时、班组数量及教师教学时间。

另有[七校有日期的考核与组件](policies/COURSE_CASES.md)及 [UNC 两年院系授课活动](census/faculty_detail/extension/unc_activity.md)。UNC 的全层次授课人员包括助教等多个角色，另列须交工作计划的教师人数。

[各校开课证据合并索引](policies/EVIDENCE_UNION.md)在同校、同季、同标识下合并可比班次，并保留原始来源分母。UNC 的[本科研究与实践指导](census/faculty_detail/extension/unc_supervision.md)另列，不能当作全体本科授课人数。

参考 [Northwestern 学院间选课](census/faculty_detail/extension/northwestern.md)的 36 格实际人次和经济系学季变化。另见[按需启用班次](trials/README.md)，合成实验仅在指明的教室权限和预留资源下检验。

[Cornell 历史共选总量](census/faculty_detail/extension/cornell_cohort.md)分开记录同班学生对、每生修课人次与按人累计课程对。[UC San Diego 的三门秋季课程](policies/SAN_DIEGO.md)按课号和班别关联实际时刻、计划限额与停课日期。

## 原有单人本科排课时间检查

新开发分支保留旧版四年样本。新增的[逐学期观测](catalogs/plans/README.md)独立采集。用 `python -m university.pathways` 生成学期和年级工作簿。规划表没有说明年级时保留空白。MIT 的 6-4 在工程学院和计算学院两次链接同一张学位图。原目录保留两条，路径模型按一个项目、两个学院计。UCLA 的 0452 区分 BA 和 BS，0453 对应不同学院，均保留。

这是 WFLA 排课系统的独立研究模块。它在单一校区、单一学期内，为一份课程清单选取不冲突的班次。程序只读本地数据，不连接教务系统或学生数据库。需要 Python 3.10 及以上，核心模块只用标准库。

## 快速试排

在本目录运行以下命令。

```sh
python plan.py sample.json
python test_timetable.py
```

示例使用 UIUC 2026 年秋季公开的部分班号，需求是人为构造的。周一、周三中午的 [ECON 102](https://courses.illinois.edu/schedule/2026/fall/ECON/102) 36253 与 [MATH 101](https://courses.illinois.edu/schedule/2026/fall/MATH/101) 69244 撞课。经济学改为 46770 后，周一、周三的课从 13:00 开始。程序保留 [CS 307](https://courses.illinois.edu/schedule/2026/fall/CS/307) 77586 对应的周二、周四主课和周五讨论课。

结果只证明所给时段可共存。课程是否可选还受独立注册的讨论课、先修、身份、可用名额、同课异号、学分和其他限制影响。

## 接入其他大学的数据

参照 sample.json 填入校区 campus、学期 term、默认首末日期 first 和 last，以及 requests 数组。全部时刻使用当地时间。每门 course 只有一个需求，options 列出允许的替代组合。每个组合用唯一的 ref 标识，meetings 列出该组合必须参加的所有时段。联选关系要先经校方核实，再把允许的班次组合展开成不同选项。

每个时段的 days 用 MTWRFSU 表示周一至周日。start 和 end 采用 24 小时制。可用独立的 first 和 last 限定半学期或单次课，日期含两端。omit 可填不授课日期列表。遇到补课就另加一个首末日相同的时段。blocked 可填写不可用时段。gap_minutes 是同日两个时段之间至少保留的分钟数，默认零，结束与开始相接时允许选入。

程序检查每门课的全部候选项，优先处理选项较少的课程。fits 给出一组满足条件的班号，conflict 给出在当前选项下仍有冲突的一组需求，删除其中任意一门后该组可排。缺少时刻、空选项或无效的星期组合会触发输入错误。不能把待定时间当作空闲。只适合单人小规模选班，搜索最坏情况随选项组合数增长。

## 复核配套研究数据

复现包另含 2026 年 12 月 19 日整理的 schools.json、meetings.json 及 results 目录。在解压后的目录运行以下命令即可从时段快照重新计算四个情景，原有结果会保留。

```sh
python benchmark.py meetings.json new-results
```

schools.json 的 id 是样本编号，rank 是 [U.S. News 2027 版](https://www.prnewswire.com/news-releases/mit-claims-no-1-spot-in-us-news-2027-best-colleges-rankings-302885278.html) National Universities 排名。完整学校名次使用 [Forward Pathway](https://www.forwardpathway.us/us-colleges-ranking) 和 [PrepsReview](https://www.prepsreview.com/data/us-university-rankings-2027.csv) 两份二手资料交叉比对。每校含校历、周课时段和专业。每个专业的 years 四项是分年线索，空值表示未核到对应年级，其他要求见 other。部分版本是历史示例。blocks 的 standard 是模板，section 是公开开课样本。

meetings.json 收录四校十个学科样本。学校、科目和 ref 共同标识班次，index 是班次内的时段行序。complete 表示整组行是否都有固定时间。url 为课表出处。没有保存师生信息或课堂描述。二次整理仅重算结构化数据，校方网页更新后需要重新取数和复核。

- [康奈尔课号规则](https://courses.cornell.edu/general-information/course-numbering/)下取 1100–4999 的 CS、ECON、MATH、BIOMG。
- [UIUC 课号规则](https://catalog.illinois.edu/general-information/)下取 100–399 的 CS、ECON、MATH、MCB，两项状态代码均为 A。排除本科研究生共用的 400 级。
- [NYU](https://cs.nyu.edu/dynamic/courses/schedule/?semester=fall_2026) 仅取 CSCI-UA，排除已取消班。保留线上课与习题课。
- [Wake Forest](https://math.wfu.edu/semester-schedule/) 仅取[本科目录](https://bulletin.wfu.edu/undergraduate/departments-programs/mathematics/)内 MTH 课程。112-E 有两行，104 分上下半学期。
- 课号与学生年级分别统计。课程号的首位不能说明就读年级。一个课程号的各个班次都计入样本，结果没有按学生数加权。

## 289,824 种假设组合

固定康奈尔（id 15）与 UIUC（id 39）的整学期班号，要求 8 月 24 日开始，分别在 12 月 7 日、12 月 9 日结束。每个班号须含 LEC 或 Lecture，所有关联行均有起止时刻。每个学科取一个课程号，遍历 CS、ECON、MATH 三科的笛卡尔积，另测加 BIOMG 或 MCB 的四科组合。没有实际学生志愿，所有组合等权。仅检查常规周，忽略节假日与通勤缓冲。

以课程号内最小数字班号为基线，然后允许任意换班。同一班号的各时段整体参加。第二套实现直接按原始日期和时间构建两两冲突关系，逐个需求穷举校验。两者的可行性判断须一致，返回的每份方案也要通过校验。

results 下文件名的两个数字依次指学校 id 和科目数。first_ref_fits 和 any_ref_fits 分别表示基线、允许换班后是否可排。最后一列按学科顺序列出一组班号，空白代表找不到方案。四种情景分别报告，不能合并为全美成功率。

在固定课程及可用班次的情况下，即使穷举也无法消除所有冲突。想检验真实的 95% 目标，应按学校、专业、年级和学期预留独立请求，先冻结全部有效申请，再统计规定时间内满足全部课程、联选、资格、名额及资源限制且经独立复核的申请数。缺资料、超时和无解均计入分母。此项尚未完成。

[UCLA 历史样表](catalogs/pathways/tassels/README.md)覆盖 36 个目录条目，分列三年和四年路径。4 个学分异常案例仍在核查表内。[UC Irvine EASE](census/faculty_detail/extension/irvine_ease.md)区分有优先注册的首年组合、历史分组和学校公布的分组人数上限。

[教学工作量与共选分母工作簿](census/faculty_detail/extension/activity_report.md)可用 `python -m university.census.faculty_detail.extension.activity_report` 生成。22 个工作表同时保留学期、计数对象和原表差异。

[USC Viterbi 2026 年分表](catalogs/pathways/viterbi26/README.md)逐格转录 33 张本科培养图，并把与旧版可对照的 991 个位置、35 项规则线索和待核差异整理到同一工作簿。

[Vanderbilt 文理学院](catalogs/pathways/vanderbilt/README.md)将 46 个专业与 58 份制度和方向资料逐项对应，保留旧版 AXLE 样图。[USC 逐班校历](policies/USC_DIALOGS.md)已核对首批六门 CSCI 的 47 个班号，实际出勤和联选限制仍待核。

[USC 秋季课程交叉核对](catalogs/pathways/viterbi26/FALL.md)逐项核查 902 次课号引用，独立检查两个版本 218 个秋季栏。另见[组件和集中期末](policies/USC_FOCUS.md)、[第二批逐班校历](policies/USC_CORE.md)。[Wisconsin 66 组首年方案](census/faculty_detail/extension/wisconsin_figs.md)与[两组历史报道](census/faculty_detail/extension/wisconsin_history.md)分开记录。

[整组联选与班额调剂](campus/README.md)支持按许可精确选择班号组合。工作台选「整组注册与资格限制」查看最大流识别的 12/14 反例，再选「相同总名额 · 授权调剂」重新联合排课，比较调剂前后的分班与班额。

[九校本科层次复核](policies/LEVEL_AUDIT.md)保留 3,369 条时段的依据，工作台只叠加可逐号或按明确层次核对的 1,859 条。`python -m university.policies.level_book` 生成 41 校主参考与九校明细。另见[Duke 交叉培养](catalogs/pathways/duke/README.md)、[Boston College 同期共选](census/faculty_detail/extension/bc_pairs.md)。

[Wisconsin 首年联选实验登记](madison/design.json)冻结 66 个 FIG 的所有必选课、9 个条件、38 次运行和校历、教室、来源哈希。人员与授权为仿真假设，实验室和时刻缺口不代填。[Boston College 近期注册差错](census/faculty_detail/extension/bc_current.md)区分具体课对与全部受影响人数下界。

[Wisconsin FIG 联选实验](madison/README.md)可从公开来源复建每个组的申请和联选组合，按同一教学日期、教室和人员账本运行四种算法。另见[教室容量冲突与设备核查](policies/MADISON.md)和[时刻待补清单](census/faculty_detail/extension/wisconsin_check.md)。

[专业目录第 4 版](catalogs/pathways/reach4/README.md)纳入 Duke 与 [Virginia](catalogs/pathways/virginia/README.md)，4,332 个主条目中 3,189 个有关联材料，379 个有同一份样表的一至四年课号。另见 [Duke FOCUS](census/faculty_detail/extension/duke_focus.md) 和 [USC 写作课 287 个班号的实际教学日期](policies/USC_WRITING.md)。

[Wisconsin FIG 运行记录](madison/results.jsonl)完整保留 38 次局部仿真。执行 `python -m university.madison.results --xlsx output/research/madison-fig.xlsx` 可逐人复核并生成课程组合、负荷、排课变动与教室缺口表。

[BU 联选规则](census/faculty_detail/extension/bu_teams.md)保留院内同组和院外选修的边界。[USC 工业工程与数学](policies/USC_PRESSURE.md)按 29 个班号核对教学日期，并列出三门课组合同时不可行的实际冲突。

[同资源重排复测](madison/README.md)在原有教室和师资中重新选择地点。基准 840/1,320 提升到 880/1,320。18 次局部仿真均未达到 95%，统一强度下新增学生的周四峰值仍超保护线。

[工作台联选视图](web/README.md)从完整分配记录还原每个组的申请与结果，按组号切换周课表。另见 [Yale Directed Studies](census/faculty_detail/extension/yale_studies.md)、[Michigan 工程学期序列](catalogs/pathways/annarbor/README.md)、[Boston University 教室](policies/BOSTON_SPACES.md)及 [USC 001 与 014 分区](policies/USC_PARTITIONS.md)。

[固定名册后调课](campus/README.md)保留每人的班号，分别保护师生个人峰值和相邻高负荷次数。[Berkeley 生物课](census/faculty_detail/extension/berkeley_bio.md)核对 2026 春联选关系、人数与实验容量异常。[Johns Hopkins 班车](policies/HOPKINS_SHUTTLE.md)按方向和候车时间核对跨校区转场。

[第五版专业索引](catalogs/pathways/reach5/README.md)纳入 Michigan Engineering 和 [Tufts](catalogs/pathways/tufts/README.md)。4,332 条中 3,274 条有关联资料，2,198 条具名，1,024 条有培养样例，687 条给出年级课号，381 条在一份样表中覆盖四年。有 1,058 条尚缺资料关联，不能据此推算真实需求。运行 `python -m university.directory --out output/research/directory-v5` 导出 Excel 和 JSON Lines。

[22 份同班调课](madison/README.md)及原先 56 份对照已接入[工作台](web/README.md)。另见 [Berkeley 物理关联登记](census/faculty_detail/extension/berkeley_physics.md)及 [Johns Hopkins CS 院系复核](policies/HOPKINS_CS.md)。

[Johns Hopkins 秋季本科检索](policies/HOPKINS.md)与 [Homewood 技术教室](policies/HOPKINS_ROOMS.md)分开记录 2,529 个登记键及 89 间教室，保留撤班、翻修和日期冲突。另见 [Berkeley Data Science](census/faculty_detail/extension/berkeley_data.md) 和 [EECS](census/faculty_detail/extension/berkeley_eecs.md) 的共享占位与限额变化。实际预留或课堂空间未核实的班次不可计入可用席位。

[Homewood 教室压力](homewood/README.md)先登记两种场地口径、两种合班假设及逐栋关闭情景。另见 [KSAS 高峰排课规则](policies/HOPKINS_RULES.md)和 [USC Dornsife 四年样表](catalogs/pathways/dornsife/README.md)。

[第六版专业证据](catalogs/pathways/reach6/README.md)增加 93 个 USC 目录 ID。按相同主索引，3,367 条有关联，1,117 条有培养样例，780 条有年级课号，433 条有同表四年课号。另见 [Dornsife 秋季时刻交叉核对](catalogs/pathways/dornsife_fall/README.md)，[UVA Engagements](census/faculty_detail/extension/virginia_engagements.md)、[UVA 历史房间统计](census/faculty_detail/extension/virginia_space.md)及 [Homewood 班表容量检验](homewood/README.md)。

[Wisconsin 休息保护](madison/README.md)完成 66 次固定分班比较，用工作日子集下界解释教师 P95 持平的原因。参见 [Homewood 原容量结果与新登记](homewood/README.md)、[JHU 跨列复核](policies/HOPKINS_LINKS.md)和 [Berkeley 化学登记交集界限](census/faculty_detail/extension/berkeley_chem.md)。

[Homewood 固定教室实验](homewood/README.md)逐件核验每周重复班在每个教学日的实际占用。另见 [Johns Hopkins 共修语义](policies/HOPKINS_COREQS.md)及 [Berkeley EECS 工作量](census/faculty_detail/extension/berkeley_load.md)。

[固定教室复核结果](homewood/README.md)含原容量未安排量和单独的额外空间最小间数。另见 [Harvard 专业要求与跨校替代](catalogs/pathways/harvard/README.md)、[Michigan 年级之外的注册分母](census/faculty_detail/extension/umich_audit.md)及 [Johns Hopkins 新生选课资格](policies/HOPKINS_FOUNDATION.md)。

[分层选课](diagrams/README.md)将同一组大量学生的选择表示为整数流，可在工作台或命令行以 `flow` 运行。跨院校准另见 [Illinois 校园 IU](census/faculty_detail/extension/illinois_connections.md)与 [Berkeley 开课和授课单位](census/faculty_detail/extension/berkeley_credit.md)。

[三种求解方法的 24 次合成比较](diagrams/README.md)含逐人分配和枚举上限记录。[Homewood 停楼恢复](homewood/README.md)登记原场地预算下的缺口下界与修复实验。新增 [Illinois 学期和非四年培养表](catalogs/pathways/illinois/README.md)、[Georgia Tech 学籍](census/faculty_detail/extension/gatech_standing.md)与[课程学分](census/faculty_detail/extension/gatech_credit.md)、[Florida 学业负荷](census/faculty_detail/extension/florida_load.md)、[UCSD 数学课表](policies/TORREY_MATH.md)和 [Wisconsin 班次时刻缺口](policies/MADISON_FIG.md)。

[第七版目录](catalogs/pathways/reach7/README.md)将 Harvard 和 Illinois 的新增资料纳入全校逐专业索引。[分层选课](diagrams/README.md)增加 `fair_flow` 选项，在满足前序服务目标的方案中精确提高最差组覆盖比例。另见 [Berkeley EECS 场地与班号](policies/BERKELEY_SPACE.md)。

[最差组复测与个人得失](diagrams/README.md)提供同资源下八组备选方案。另见 [UW–Madison 四级注册学分](census/faculty_detail/extension/wisconsin_credits.md)、[Berkeley 同堂核查](policies/BERKELEY_JOINT.md)、[联选与候补](policies/BERKELEY_ENROLLMENT.md)及 [USC 工业工程时刻修复登记](viterbi/README.md)。

工作台加入[固定教学安排的组间调剂](diagrams/README.md)，用两套完整分班记录互换的方式比较尚未公布的备选方案。另见 [Penn 培养路径与学分模板](catalogs/pathways/penn/README.md)及 [UCSD 数学与考试预约](policies/TORREY_TESTING.md)。

[USC 工业工程时刻冲突复核](viterbi/README.md)覆盖公开班表与假设请求的联排。另见 [UCSD 选课轮次和超额登记](policies/TORREY_ENROLLMENT.md)、[UW–Madison 学院与年级学分交叉](census/faculty_detail/extension/wisconsin_colleges.md)及[教师平均教学量](census/faculty_detail/extension/wisconsin_faculty.md)。

[三版分组取舍](diagrams/README.md)逐项对照最低比例、完整者得失和日峰值。[Cornell](catalogs/pathways/cornell/README.md)保留 91 项核对依据，其中一项硕士记录单列。UCSD 另见[历史院系评审](census/faculty_detail/extension/ucsd_reviews.md)、[逐班例外](policies/TORREY_CLASSES.md)与[考试冲突](policies/TORREY_EXAMS.md)。

[USC 第一轮完整分班档案](viterbi/README.md)含合计 200/202、目标组 36/38 的反例。UCSD 的[历史书院与专业统计](census/faculty_detail/extension/ucsd_college.md)分别校验入学类型、学院和院系边际，未将新生身份当成年级。

[USC 工作台](web/README.md)可直接重放 30 个条件下的三种排法，查看两个分母、时段变动和缺额。培养证据[第八版](catalogs/pathways/reach8/README.md)另核对 Penn、Cornell 及 Michigan LSA 的原目录。新增 [Wake Forest 学籍统计](census/faculty_detail/extension/wake_standing.md)、[Berkeley 数学课](policies/BERKELEY_MATH.md)与[跨系考试预约](policies/BERKELEY_WINDOWS.md)。

[USC 同室错时与报名上限](viterbi/README.md)分原有名额和假设增额逐项验证。新增 [Princeton 本科要求](catalogs/pathways/princeton/README.md)、[Berkeley Economics 课程表](policies/BERKELEY_ECON.md)和 [Tufts 学士项目交叉](census/faculty_detail/extension/tufts_program.md)。

工作台支持切换 USC 同一组原始请求的[固定教室、共用教室与单列增额](web/README.md)。[Berkeley 跨系时段](policies/BERKELEY_STAFF.md)仅把相同教学署名当作待核线索。Boston University 的[工学院](census/faculty_detail/extension/bu_engineering.md)和[生物医学工程](census/faculty_detail/extension/bu_bme.md)按不同统计时点分别核算。

[Homewood 第四轮](homewood/README.md)保持关楼前已登记课表，增加保护组缺口证书和同一教室的跨日核验。[UChicago 探索与专业样表](catalogs/pathways/hydepark/README.md)、[Berkeley 学分和组件](policies/BERKELEY_CATALOG.md)、[Cornell 历史学籍](census/faculty_detail/extension/cornell_standing.md)分期记录。

[Homewood 第三轮结果](homewood/README.md)覆盖 180 个停楼情景的四种处理结果。新增 [Berkeley 先修和并修](policies/BERKELEY_REQUIREMENTS.md)、[跨课考试](policies/BERKELEY_EXAMS.md)及 [31 校 CDS 入学身份](census/faculty_detail/extension/cds_entry.md)和[其余 10 校核对](census/faculty_detail/extension/cds_more.md)。

[UCLA 2026–27 本科培养结构](catalogs/pathways/westwood/README.md)核对 145 个目录页，将 141 份课程树中的版本差异与正式选课资格分开。

[第九版专业核验](catalogs/pathways/reach9/README.md)在原目录 4,332 个 ID 上保留 11,972 条证据关联。运行 `python -m university.directory --out output/research/directory-v9` 可重建明细、来源和入学身份九张表，同时输出 `program-coverage.jsonl` 与 `entry.jsonl`。工作台在院校证据中同步读取这些本地数据。[Berkeley 工院 2026 秋](census/faculty_detail/extension/berkeley_college.md)的 4,268 名本科生和 4,328 次专业归属分开存放。[数理课与实验](policies/BERKELEY_EXTENSION.md)区分明列与推断联选。

[Berkeley 工程示例课表](census/faculty_detail/extension/berkeley_paths.md)保留 12 条路径的 46 个秋季年级组合，另查 [Gateway 教室与 CS 170 活动](policies/BERKELEY_GATEWAY.md)及[排课时刻和审批例外](policies/BERKELEY_BOOKING.md)。[Homewood 第五轮登记](homewood/reserve.json)另列局部恢复的两档假设备用室预算，不更改零增量对照。

[UCLA 每周课程负荷](catalogs/pathways/westwood_load/README.md)从 339 个课页提取活动，课内和课外时数分开，无法定位到日期的课外学习不分摊到上课日。[备用室搜索与复核](homewood/README.md)以相同受损范围量化两档恢复目标的额外资源需求。

[Berkeley 经济系联合分班登记](berkeley/README.md)保留 5,431 次讲授登记和 4,507 次讨论登记，并按三种同修程度分别冻结合成名册。[MATH 53 和 54](policies/BERKELEY_DISCUSSIONS.md)增加 60 个正式小班关联和[逐班日期](policies/BERKELEY_MATH_DATES.md)。[UCLA 数学与计算机组合](catalogs/pathways/westwood_clock/README.md)对比不同时刻的空档和早晚时段。

### Berkeley 的 5,431 次课程请求与分班上界

[经济学对照与重放](berkeley/)按已登记的 18 个情景保留 54 套可重建模拟分班。全部有固定课表下的整数上界和同数可行见证，5 个情景原条件下不能达到模拟总体 95%，16 个仍有组别低于该值。分组、席位、未获配原因、学生配对值和可见教师负荷可用 `python -m university.berkeley.econ_ledger --xlsx output/research/berkeley-econ-v1.xlsx` 导出。

其他新增材料包括[四课同季组件](policies/BERKELEY_TABLE44.md)、[授课与考试分开核对](policies/BERKELEY_PHYSICS_LINKS.md)、[UCLA 有日期的交付与晚间考试](catalogs/pathways/westwood_dates/)、[Georgetown 和 Notre Dame 的学院分项](census/faculty_detail/extension/college_units.md)与[Notre Dame 工程项目年级数](census/faculty_detail/extension/nd_engineering.md)。没有将专业分项填入未观察到的学生名册。

### 重复授课时段、日期与策略复核

[Homewood 第四轮](homewood/)对比了第三轮同一批常态和停楼，174/192 个全局策略得到最少遗漏时段的独立证书。180 个停楼情景在未受损项不能丢失时均有低于 95% 的受损时段恢复上限。项目不将时段转换成人数。[Berkeley 新登记](berkeley/)含 90 组个人负荷对照和 3,114 次独立讨论取消。[工程样表场地](policies/BERKELEY_CAPACITY.md)与[课程作业、考试和组队](policies/BERKELEY_LOAD.md)保留冲突和未知项。[WashU 第 4 和第 10 周](census/faculty_detail/extension/washu_term.md)按同一学期两次快照对照，人数净变化不当作退出人数。

### 跨班个人保护和停楼备用室界限

[Berkeley 个人对照](berkeley/)共 90 个独立模拟分法。九项指标均设个人上限且优先减少上课天数时，18 个情景都有人天数下降。[Homewood 的备用室下界](homewood/)对 180 个受损时段恢复至少 95% 的情景已有 171 个下界与排法相同，完全恢复的 180 个均相同。两组均不代表整校达标。

新增[Marshall 培养图](catalogs/pathways/marshall/)及[2026 秋逐项时刻核对](catalogs/pathways/marshall_fall/)，区分学期冲突、实习位置与 D-clearance。另有[Berkeley 两条路径的物理组件](policies/BERKELEY_ALTERNATIVE.md)和[101A 与 140 常规学期历史时刻](census/faculty_detail/extension/berkeley_econ_history.md)。

### 逐班取消、备用教室和来源

[Berkeley 的 3,114 次独立取消](berkeley/)全部保留原获配者和失败名册。2,872 个有直接受损者，644 个全局恢复达标，另有 2,228 个在保护与课程时刻不变时有恢复上界证据。[Homewood 追加教室数](homewood/)全部 360 项已取得上下界相等的见证。此处分别按仿真学生和授课时段计，不代表任何大学的真实验收。

[跨系工程样表](policies/BERKELEY_JOINT_COURSES.md)、[经济学期末](census/faculty_detail/extension/berkeley_econ_finals.md)、[两秋同课核对](census/faculty_detail/extension/berkeley_econ_match.md)、[USC 戏剧学院](catalogs/pathways/drama/)分别补充学分、考期、历史登记与专业届别信息。

### 目录第十版与独立学期统计

运行 `python -m university.directory --out output/research/directory-v10`。浏览器与可筛选工作簿均按[第十版](catalogs/pathways/reach10/)重建 4,332 行。关联资料 4,142 个 ID 中有 1,365 个具备示例，583 个有同表四年明确课号。余下 190 个未关联。本科目录 ID 与已完整建模的专业分列。新增[音乐学院](catalogs/pathways/thornton/)的季节、届别、方向和条件，保留按到课时长与按学分的差异。

[CMU 2024 年地点与单位](census/faculty_detail/extension/cmu_units.md)、[2026 年入学身份](census/faculty_detail/extension/cmu_entry.md)、[Emory 2022–24 年学生与学分](census/faculty_detail/extension/emory_term.md)均单列。Berkeley 的[工程课程注册与实际教学](policies/BERKELEY_ENGINEERING.md)和[CS 61C、EE 105 机考和工位](policies/BERKELEY_MACHINE_STRUCTURES.md)区分占位号、实际出勤和登记权限。

### 教室与审批预算的边界

[Berkeley 讨论名额](berkeley/)按相同模拟请求和已冻结的撤班逐项核对，保留原资源结果、假设申请的最低增额与即使批准仍达不到的事件。[Homewood 备用室](homewood/)的 180 种停楼在每次仅发生一种情景时，18 间共 1,047 座可以恢复全部此前已排、后来受损的授课时段。在限定模型中达到了必要下界。学生实际复课数量未知。

新增 [Berkeley 调课房间](policies/BERKELEY_ROOM_AUDIT.md)、[机考预约](policies/BERKELEY_CBTF.md)、[日级机考上限](policies/BERKELEY_CBTF_BOUND.md)、[Virginia 教育专业](catalogs/pathways/uva_education/)及[按实际层级列示的工程人数](census/faculty_detail/extension/abet_class.md)。[教学助理金旁证](census/faculty_detail/extension/gss_support.md)仅用于核对统计口径，未计入可排教学员工。

### 资源与个人负荷的复核

[Homewood 第八轮后续](homewood/)在固定 17 间且只发生单项停楼时，达到全部 180 次条件的 95% 受损时段恢复，最低合计 647 个假设座位。[Berkeley 相同名单和增额复盘](berkeley/)验证全部 12,456 个处理。调剂预算能缓解部分人的集中上课，也可能使其他学生恶化，按两套基准分别披露。

[Virginia 工程](catalogs/pathways/uva_engineering/)与[化工](catalogs/pathways/uva_chemical/)已与[专业年级](census/faculty_detail/extension/virginia_engineering.md)作[逐 ID 配对](census/faculty_detail/extension/virginia_link.md)。11 个项目中 7 个能连接到模板。学年、转入与样例不一致，保持独立证据。另列[文理学院人数与学分](census/faculty_detail/extension/virginia_arts.md)。

### 逐人复盘讨论班撤销

[本机工作台](web/README.md)的「撤班复盘」覆盖 Berkeley 的 3,114 个公开课表仿真事件。切换同修比例、跨楼间隔、容量口径、取消班号和恢复目标，查看六种处理、被波及者、名额成本及个人课表。只读复盘和当前工作区分开，正式验收结果不受影响。

### 目录第十一版与逐班占用风险

[第十一版专业对照](catalogs/pathways/reach11/)保持同一批目录 ID。4,332 项中 4,165 项有关联资料，1,378 项有样表，586 项有同一张表连续四个年级的课号。167 项尚未关联，另有 2,787 项已关联但暂缺样表。培养图上的年级标签不能直接推断学生的在读年级。

`python -m university.directory --out output/research/directory-v11` 重建 41 校逐项表、12,310 条证据及来源。Virginia 的[建筑](catalogs/pathways/uva_architecture/)、[数学两季班表](catalogs/pathways/uva_math/)和[助教安排](census/faculty_detail/extension/virginia_assistance.md)分别保留适用范围。另列 [Chicago 预注册](census/faculty_detail/extension/chicago_entry.md)。

UT Austin 的 [2026 秋季打印版](policies/AUSTIN_PRINT.md)有 7,806 个本科编号。用于判断跨层级共享占用的所有 11,659 个独立注册号按页复核。结合[日期区间和联上备注](policies/AUSTIN_NOTES.md)保留 4,104 对候选共用课段，不直接合并选课权、师资或容量。原打印版用于复现，后续实时变化和审批未确认。

### 逐人保护与跨学年证据

[Berkeley 个人保护复盘](berkeley/README.md)保留相同的最低增额和名单。保护日峰值、紧邻长课后在 95% 恢复目标下保留了 99.78% 的减负收益。这个比例没有用于真实全校验收。

[UT Austin 九份 CS 样表](policies/AUSTIN_CNS.md)对应 74 学期、355 项建议。另有[化学实验逐周轮换](policies/AUSTIN_ROTATION.md)、[Virginia 两季时段](catalogs/pathways/uva_register/)、[NYU Tandon 六组秋季项目](census/faculty_detail/extension/tandon.md)与[入学届至二年级申报](census/faculty_detail/extension/tandon_cohort.md)。[Johns Hopkins CS](census/faculty_detail/extension/hopkins_cs.md) 的 2026–27 BS 主修年级分别为 54、74、111、124，合计 363。口径不含 BA、第二主修和辅修。2023–24 分项与总数不符，已隔离。

### 日期、用房与实际授课线索

[UT Austin](longhorn/README.md)按印刷注册号、日历和轮换房间逐分钟复核 685 间教室、1,926 个有时刻的教学标签，并匹配 38 间 Moody 教室设施。另保留[大纲索引差异](policies/AUSTIN_HB.md)、[自冲突复核](policies/AUSTIN_REVISIONS.md)及[资格](policies/AUSTIN_NEURO.md)。

[Virginia 工程两季](catalogs/pathways/uva_pairs/)与[培养行对应关系](census/faculty_detail/extension/virginia_register.md)分别保存。[Harvard SEAS](census/faculty_detail/extension/harvard_seas.md)、[Rice 六项目](census/faculty_detail/extension/rice_abet.md)、[Johns Hopkins 工程年级](census/faculty_detail/extension/hopkins_census.md)及[课程助理](census/faculty_detail/extension/hopkins_roles.md)均标注统计单位。课程助理工作量上限不能反推出实际人数。

### 12 月 26 日 · 授课时段和同修条件

[Berkeley 讲课时段试验](berkeley/README.md)复核了 42 种组合与 108 个保留原身份的比较，104 个解附整数最优上界，4 个有不可保留原名单的证据。所有比较使用公开资料和模拟联选。[UT Austin 晚考](policies/AUSTIN_CS312.md)与[实验课日期](policies/AUSTIN_CHEMISTRY.md)另记大纲、班号、原印刷时间及歧义。补入 [USC 传播电影](catalogs/pathways/usc_media/README.md)、[Price](catalogs/pathways/usc_price/README.md)、[Columbia 三个专业的历史人数](census/faculty_detail/extension/columbia_years.md)与[Penn 辅导班要求](census/faculty_detail/extension/penn_recitations.md)。未获得新的全校验收数据。

### 12 月 26 日 · 培养目录第十二版和到校日比较

`python -m university.directory --out output/research/directory-v12` 生成[第十二版](catalogs/pathways/reach12/README.md) 41 校可筛选工作簿和逐专业 JSONL。固定 4,332 个目录条目，其中 4,190 个有补充证据、2,991 个有具名课程、1,398 个有培养样例，602 个在同一张表中能核到四个年级。仍有 142 个缺关联材料。另有 [Brown](census/faculty_detail/extension/brown_roles.md) 课程与 TA 职位、[UT Austin 联选](policies/AUSTIN_TIP.md)、[实验分组](policies/AUSTIN_LAB_INDEX.md)、[期末](policies/AUSTIN_FINALS.md)和[时段修订](policies/AUSTIN_UPDATES.md)。尚不掌握完整的当季名册、人员工时和教室使用权。

[Berkeley 到校日比较](berkeley/README.md)复核 24,912 项同批学生、同一增额的备选。院校证据新增[版本和场景分页检索](web/README.md)。[UT Austin 六门课研究](longhorn/neuro_evidence.json)保留原 3 个版本，新增同时考虑当期明示修订的第四版，所有版本收紧已核同修和考试条件。先期试算数字须与完整联合排课分开读取。

### 2026 年 12 月 26 日 · 查证教学任务，比较同一名单的不同分配

[Berkeley 撤班复盘](web/README.md)可比较十二种处理方式，其中六种在同样的增额和恢复名单下逐人限制负荷。可按匿名学号复查与最低增额的变化，另列撤班前后的主要负荷。院校证据页新增对不能保留原获配者的证明筛选，保留原人数与可恢复上界。界面不操作学校系统。

- [Carnegie Mellon](catalogs/pathways/pittsburgh/README.md) 新增 12 个目录标识的课程依据。11 个有当前资料，一个只见旧版。七张八学期路径按单元与选项重建，等待下次目录合并再更新总数。
- [Georgetown](census/faculty_detail/extension/hoya_links.md) 的 38 个联选课号有 33 个在目录出现。登记和候补分开，保留没有匹配的五个号。[Duke](census/faculty_detail/extension/duke_roles.md) 五个实习班的 UTA 安排与 [Notre Dame ACMS](census/faculty_detail/extension/nd_acms.md) 的讨论、批改和[培养样表](census/faculty_detail/extension/nd_support_paths.md)各自保留岗位、工时和联选口径。
- [UT Austin 新增 UGS](policies/AUSTIN_SIGNATURE.md)、[晚间和周末活动](policies/AUSTIN_EVENTS.md)、[大纲获取核查](policies/AUSTIN_DOCUMENTS.md)与[个别日期](policies/AUSTIN_UGS_DATES.md)保留不同来源。已登记的[后续分配检验](longhorn/neuro_followup.json)将个人长空档和全指标保护与原有分配比较。同一教学标签不能重复产生可用师资，能读到大纲也不能据此推断余位。

### 2026 年 12 月 27 日 · 个人路线与联合获配

[UT Austin 17 学分对照](longhorn/README.md)比较 216 组相同需求、相同净余量下的两种分配。独立复核 432 份方案，72 组达到模拟样本线，144 组的共享讲课池上界低于目标。完整获配者的排课峰值降至可证明的下界，长空档可能增加。全校真实验收仍待授权和独立数据。

[Cornell、CMU、Princeton 的课堂岗位](census/faculty_detail/extension/section_roles.md)按 46 个班重新核对，另列 [Wake Forest 和 Emory 的助教工作规则](census/faculty_detail/extension/ta_guides.md)。课堂岗位分钟保留每周口径，未把岗位计数或有薪上限当成可用人力。

## 2026 年 12 月 27 日的展示和审计

[直接看英语图文案例](../showcase/README.md)，或将 [HTML 交互版](../showcase/index.html)下载到本地打开。两版都保留原有教室下的容量限制，明确区分另行假设的注册许可。筛选 41 校时可以同时查[校方权限、学期和来源](provenance/README.md)。93 个校方页面支持资料可用性核查，尚无能将 12 项全校证明核实完整的院校。七表[统计工作簿](provenance/campus-sources.xlsx)另附生成及逐单元检查。

联合求解新增[分群整数模型](coordination/engine.py)和[独立枚举器](coordination/oracle.py)。运行 `python -m university.coordination.study run --out output/new-coordination` 和 `python -m university.coordination.study verify --out output/new-coordination`。首次运行需要新的目录，暂停后沿用原目录可恢复。44 个案例对照已在本地跑通并复核。50,000 人模拟中完整获配为 47,000，最差组仍可为零，完整记录单列后续复验。另登记 [Illinois 教室占用和停用实验](champaign/protocol.json)。

[41 校的两组分配对照](coordination/SCHOOLS.md)保留旧版每校完整获配名单，并在同一排课资源下对比两个发布前的转配假设。每校两种仿真的整数 K/N 均达到模拟总体线，但仍有低于目标的分组。原名单全部锁定时，82 组能增加的完整人数上界均为零。部分情景继承假设性扩容。此处没有真实学生、真实资源验收或校方应用记录。[公开时地占用](champaign/README.md)单独按日期复算，以教学分钟表述。

[工作台](web/README.md)已加入逐人负荷、峰值周定位和英语展示页，获配分子旁直接列出证据限制。[登记口径核对](provenance/MEASUREMENTS.md)区分 13 校的初始请求、注册、候补和拒绝。另见[联合分配](coordination/README.md)的第二版分组控制、容量临界值和事件上界。固定名额下，合成 50,000 人例的最差组从 0 提高到 2/3，完整人数仍为 47,000。只有分别满足教学许可和教室容量两项条件，才可能在另一组假设下给 47,500 人同时安排完整课表。

[Illinois 逐栋停用结果](champaign/BUILDINGS.md)把受影响的已知教学分钟、限时内能恢复的分钟和超时候选分开。另核对[41 校教室使用条件](provenance/ROOM_SCOPE.md)。本次按目录统计和推算的均为场地层面资料，未将场地数或教学分钟计入逐生通过条件。

[Teaching roles at each institution](provenance/TEACHING.md) separates fall 2024 IPEDS instructional headcounts, FTE and available graduate assistant figures from the authority to teach in a particular term. [Paired Illinois building trials](champaign/PAIRED.md) show the 41 independent full-building closures before and after pruning. Both versions retain identical room minutes when late plans are included. Neither measures individual enrollment. The [online event protocol](coordination/online-protocol.json) separates advance indexing from measured repair and raw replay on synthetic rosters.

[本科目录第 13 版](catalogs/pathways/reach13/README.md)逐项列出 [CMU 和 Vanderbilt 的新增关联](catalogs/pathways/reach13/evidence.md)。4,332 个招生目录 ID 中 4,217 个有至少一条培养来源，1,409 个有样表，607 个在同一张表的四个年级均有课号。新增 27 个 ID 中，17 个有 2026–27 依据，9 个仅有旧版，1 个面向未来。未取得样表的 2,923 个仍是缺口，不能按 ID 计算全校选课成功率。

[Placement comparison](coordination/placements-protocol.json) keeps distinct physical assignments for instructors and rooms while pooling indistinguishable registration choices. The [timed recovery study](coordination/online_study.py) measures incident preparation separately and includes the complete timetable review and serialization within the online clock. Use new folders for any independent replication.

[校方来源目录](provenance/ATLAS.md)及[可筛选的三表工作簿](provenance/campus-atlas.xlsx)把同一批 41 校访问依据、课表入口、教室权限、教师角色和已查的注册定义按网址去重。保留 203 条观察及 202 个原始链接。它汇总既有记录，进度表不额外增加学院、学生或重复试验。

[本地目录查询](web/README.md)按项目和方向搜索，逐条标记新增材料所支持的学年，保留旧版导出。`python -m university.directory --help` 列出版本选项。新版本工作簿包含 12,557 行依据，和上一版相比增加 90 个项目、网址、指标组合，同一项目可能有多条依据。

[新排求解器](coordination/fresh.py)尝试用原定房间、授课时间和教师安排完成全部学生的选课，同时核对开班和名额下界。它不接收任何原有学生分配。只有上下界均一致时才能确认所测目标已达最优。若原定位置存在冲突，则在余下预算内重新选择位置。六个小例共 408 个候选逐一复核，与[独立枚举](coordination/fresh_audit.py)一致。合成规模比较须另读冻结的原始试验。

[封存研究与本机复核](confirmation/README.md)在审核前后绑定同一学期、完整人口和唯一尝试。运行 `python -m university.confirmation matrix` 查验正式单元的证据缺口。运行 `python -m university.confirmation demo --out output/rehearsal` 和 `python -m university.confirmation check-demo output/rehearsal` 重放 71 个虚构方案。公开数据均无真实全校判定。[证据复查](confirmation/RESEARCH.md)说明教务统计与研究论文各能支持哪些结论。

[伯克利未成功的选课记录](provenance/berkeley_demand/README.md)重算 2024 秋和 2025 春的历史课程表。反复出现紧张的 245 个课程标签中，两个学期分别有 20 条和 19 条课程记录同时出现零候补和正拒绝。报告按班次与学期去重，人可以跨班重复。等待人数不能替代完整需求，已列上限也不能直接视为可用席位。两个学期均只记作局部历史参考。

[只读校验索引](coordination/readonly.py)限制在一次原始验证内复用字典键，不跨请求共享。必须与原始逐人复核完全相同。另有[固定注册下的师生体验协议](coordination/welfare-protocol.json)，将既有时段下不可改的个人峰值与带权取舍区分。两项实验均不得产生真实全校通过值。

[英语招生展示](../showcase/README.md)现在可按两校对比秋季校历，查看 202 个网址、203 项说明与各校缺口，导出不含个人记录的 JSON。浏览器回归遍历 1,640 个有序校对与原有取消事件。展示仍使用[第十三版培养资料](catalogs/pathways/reach13/README.md)及同一进度表，未增加新的全校试验。

[教室停用的可核算下界](champaign/README.md)和[固定选课下的负荷研究](coordination/welfare-protocol.json)将既有资源锁定后，分别检验找不到更优方案的原因和逐人的可能损失。第十三版[目录剩余清单](catalogs/pathways/reach14/cohort.csv)从全部登记标识重算，14 校共 115 项待核。它们仍在原分母中。

[41 校选课证据](provenance/registration_signals/README.md)区分志愿、候补、被拒与获配。新增 41 个来源与前一批去重后共有 239 个网址。部分只可核实制度。[102 组联合分班比较](coordination/PLACEMENTS.md)保留 5 万人初排未找到有效解和超时未恢复的记录。[Illinois 教室第三轮](champaign/CERTIFIED.md)用同一批 351 次假设事件与三种策略检查了 1,053 份解的界，644 个单元在分别关闭整栋楼的最优结果中仍无安排。这些资料不足以计算真实全校获配率。

[为什么有 41 校](provenance/rank_audit/README.md)按学校核对国别综合排名、并列与边界。[历史搬迁](provenance/relocations/README.md)把实际班次迁移与恢复人数分开。[MIT 候补分母](provenance/mit_pilot/README.md)和 [Berkeley 分班限制](provenance/berkeley_linkage/README.md)列出公开数字能够支持的范围。[100 人演练](confirmation/EXERCISE.md)逐项对照 71 份虚构安排，含 14 个获配人数不足的必测场景和 5 个变动超限场景。

[各校实际停课与恢复公告](provenance/disruptions/README.md)收录 15 校 17 起事件，分开记录影响单位、计划及事后确认。与逐间换房公告合计覆盖 16 校。[Brown 教室及授课时段](provenance/brown_blocks/README.md)按 Fall 2026 规则复核原有 42 个本科及本研混合班次，匹配由 31 个增至 40 个。仍缺课程申请、实际授课人员、教室使用权与逐生恢复资料。

[25 校教学连续性资料](provenance/continuity/README.md)增补 28 条校方记录，含教学模式、转轨、特殊访学生接纳、准备情况及范围说明。与前两次复核合并后，41 校均有背景材料。分学院的开课数、参与人数及受访人数彼此分开，不能计算学生恢复率。

## 原始登记、培养项目与恢复时限

- [第十四版核对表](catalogs/pathways/reach14/README.md)逐一复核 14 校此前无关联的 115 个招生项目编号。4,332 个编号中 4,322 个至少关联一份材料，只有 611 个能在同一张样表定位四年的课程代码。含历史版本、未来项目和未注明学年记录，不能由此推断所有专业可以排课。
- [Cornell 2019 秋匿名登记核验](provenance/cornell_enrollment/README.md)用两条计算路径复核 83,024 条本科层次登记，含学士前继续教育。只发布汇总。[预登记的共选冲突研究](ithaca/protocol.json)会保留出现一次的课程对并分开计数冲突人数和冲突对。
- [合成应急交付计时](coordination/ONLINE.md)的 16 次对照覆盖 800 至 50,000 人。固定教学历史时两起停用需共用备班资源，两个方法均最多让 150/300 人恢复。单次停用在 1 万人规模下使用预建索引通过 20 秒本地目标，在 5 万人规模下仍超时。另登记[师资边界](coordination/duty-protocol.json)和[假设授权对照](coordination/duty-expansion-protocol.json)。

[第十四版项目说明](../showcase/schools.md)已接入英文离线页和本机工作台。可以逐条核查 115 个先前无资料关联的编号、对应年级学期和具体缺项。另见[中途恢复上界与最少改动的验证方法](relief/README.md)及[教师授课上界预登记](coordination/duty-protocol.json)。

### Reconstruct an enrollment and read real teaching clocks

[Fresh assignments](coordination/FRESH.md) compare three methods on four synthetic sizes. A trial with 50,000 students, 150,000 first choices and no prior student awards returned all 50,000 complete. The physical timetable was available to the algorithm. [Timing context](coordination/FRESH-HOST.md) and [a preregistered test without the suggested placement](coordination/new-offerings-protocol.json) explain that boundary.

[The Cornell clock audit](provenance/cornell_clocks/) keeps the 2019 and 2026 weekday, time and session evidence separate from [anonymous realized registrations](provenance/cornell_enrollment/). In the 2026 UG / MAIN / ITH slice, 327 rows match an ambiguous midday slot. Of the 4,305 records matching unambiguous patterns, 169 touch protected time. Neither observation grants permission to move a class.

### Who actually recovered?

[All 94 synthetic repairs](relief/FINDINGS.md) include six arrival scenarios with separate seat limits, edit ceilings, matched student and faculty load changes and a complete rollback recipe. Among 21 required original incidents, 7 met overall, recovery, no-loss, time and edit targets. Just 5 cleared the group checks too. Equal totals conceal 200 changed beneficiaries in each direction across nine incidents. These comparisons never enter an institutional acceptance cell.

[Berkeley's published transaction totals](provenance/berkeley_events/) separate the actor, the status flag and the outcome. An unexplained count difference remains. The [Cornell development experiment](ithaca/) predefines a second distinction between reducing course clashes and helping the people who experience them.

### What had to be ready before the incident?

[Eight paired synthetic disruptions](coordination/READONLY.md) separate prior preparation, a validated response, and a second unmodified check. The 50,000-person case took 133.41 seconds to prepare. After one incident, all 150 impacted students were restored in 16.846 seconds on the measured machine. With two simultaneous shocks, only 150 of 300 recovered. The pre-event work, timing conditions and the additional offline checks matter. See [the local command for a first timetable](coordination/PRIVATE-OFFERINGS.md).

[Which schools publish usable enrollment records?](provenance/archive_screen/) This screen covers the target list, named sources, anonymous studies, cross-term duplication and limits on access. It has one reproducible set of actual registration links. The initial demand population remains unverified everywhere.

### A gain for one student can be a new clash for another

[At Cornell](ithaca/RESULTS.md), the observed registration links are real. The assignment of classes to equal slots is simulated. In one 20-slot test the count of people with a clash fell by 13, but the paired records show 123 gains and 110 losses. [The comparison](ithaca/paired.json) is public at the aggregate level only. The [next study](ithaca/resolution.json) will test tighter bounds without changing those observations.

[USC Architecture](catalogs/pathways/reach15/) provides a 2026–27 plan totaling 128 units. [The adjacent degrees](catalogs/pathways/reach15/college.md) also reveal two one-unit differences. [A ten-minute change of class](catalogs/pathways/reach15/fall.md) illustrates why room locations and approvals matter even with a printed timetable.

### Building without a suggested timetable

[Four fresh starts](coordination/NEW-OFFERINGS.md) remove suggested teaching locations, instructors and meeting times but keep every approved option, hard lock, request and resource. The first three cases reached complete assignment. The 50,000-person case returned UNKNOWN, including a full joint fallback. [The next comparison](coordination/connected-offerings-protocol.json) tests decomposition under the same limits and [a separate check](coordination/physical-changes-protocol.json) will count physical differences for people.

[Search for a smaller palette of class slots](ithaca/RESOLUTION.md) explains a follow-up on recorded enrollments, its independent checks and why an unresolved local conflict does not by itself prove a resource shortage.

### Costs hidden by a smaller clash count

[Seven choices on each roster](coordination/WELFARE.md) compare the original, fresh, protected, weighted and room-exchange schedules for 800–50,000 students. No protected personal metric deteriorates in the default. Both roles' peak loads also stay unchanged. The equal-weight experiment moves all 350,000 adjacent high-intensity pairs at the largest size, creating 87,500 early meetings and 262,500 long gaps. The pairs count student occurrences across dates. Unobserved faculty preparation and grading minutes stay unknown.

The [resource decomposition](coordination/connected_offerings.py) tests an alternative first-stage construction after a failed start at 50,000. [A separate workload bound](coordination/duty_envelope.py) checks which temporary changes to teaching permission might suffice on the original incident scenarios. Neither change rewrites the measured controls.

### Can those appointments actually be used?

[Georgia Tech room calendars](provenance/atlanta_bookings/) and [three Honors guides](provenance/atlanta_honors/) show why a displayed free day or a second component code can overstate capacity. Only 295 of the 443 equipment-directory rooms have identical identifiers in the 334-room weekly view. Ten paired course requirements carry 244 printed places per edition. Adding each component's share a second time would double count the published entitlement.

[The authorization experiment](windows/) implements a separate 112-cell synthetic comparison of pre-event class separation and changing permission to use existing rooms. [Faculty cuts](coordination/faculty_cut.py) bound unavoidable losses from missing teachers. [Physical changes](coordination/physical_changes.py) distinguish a different option identifier from a changed appointment or personal schedule.

### A ten-minute transfer at USC

[Read the school comparison on GitHub](../showcase/schools.md) or [download and open the single-file study](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/index.html). Select USC to try a five-, ten- or fifteen-minute walk between two Monday classes. The official sample plan and the Fall 2026 schedule are distinct observations. Two unverified room locations and an approval requirement make the connection conditional. The analyst view in [the local workbench](web/README.md) uses the same audited course, plan and term identifiers.

### What improved, who lost and what stays locked

[Compare the two Cornell projections](ithaca/BOUNDS.md). The joint graph fits in 31 abstract slots with a peak of 3,817 registrations. In another case the number of clashing class pairs fell by six and 216 more people had a conflict. [The next lower-bound check](ithaca/fractional.json) and [a separate repair design](ithaca/clusters.json) preserve both results.

[USC's catalog links](catalogs/pathways/usc_arch_load/) produce different matches depending on the use of printed or linked course numbers. [The local assignment interface](coordination/LOCAL-ROUTING.md) separates approval-preserving supplementation from a new joint schedule. Existing closures and incomplete awards stay fixed in the first operation.

### 人数如何对应到排课

[MIT 历年本科人数、第二专业与合聘](provenance/mit_calendar/)区分同一人在专业表、师资表和课程需求中的出现次数。[Georgia Tech 秋季教学班核对](provenance/atlanta_oscar/)保留 405 个 CRN 和两种联选角色。直接核验与公开索引转录分列。跨表冲突、师资可用时间和原始请求均不以估计覆盖。

### 恢复上限与考试周

[合成授课量证据](coordination/DUTIES.md)分开原时限、离线可行解和授课上界。双故障的受损群体仍差 135 人。[Georgia Tech 期末日历](provenance/atlanta_exams/)保留不同时点的两个版本和 120 对潜在冲突。假设的考试许可单列。

### 两天的转场方向

[USC 双向换课示例](catalogs/pathways/usc_arch_load/studio/)把 74 行培养示例对应到秋季课程。对照周二和周四可以看到，把一节课整体延后会缩短另一天的转场窗口。两个教学示例共用同一对课，具体教室和个人许可待核实。

### 完整联合求解和独立检查

[新排 50,000 名合成学生](coordination/CONNECTED-OFFERINGS.md)从同一批无提示输入得到 4,000 个班、150,000 项首选和零硬违规。原 UNKNOWN 保留。[假设授课额度](coordination/DUTY-SENSITIVITY.md)另列恢复人数、额外分钟和个人代价。[Illinois 考试预约证据](provenance/illinois_assessments/)解释为什么取消数、预约数和最终考试组合需要分别计数。真实全校单元仍缺有效输入。

### 防止损失与事故后恢复

[112 个合成情景](windows/RESULTS.md)固定真实验收字段为空。把高负荷课程分日可减少转场失效和连续上课时间，代价是到校日增加。每个情景均展示有上限与取消上限的对照。额外 4 个实验室改动均附房间时段证据。

### 把一次冲突追踪到同一人

[在浏览器查看 Cornell](../showcase/ithaca.md)比较 22,051 名历史登记者和其中的本科编码组。学生人数不变时仍可能有人获益、有人受损。[Michigan Ross](catalogs/pathways/ross_bba/)分列四个本科年级的注册规则。[教师工时边界](coordination/DUTY-ENVELOPE.md)覆盖 800 至 50,000 人。[本机预检](coordination/LOCAL-REVIEW.md)说明如何核实去标识申请以及无法从表格确认的字段。

### 先查冲突来自哪一天

[Michigan 冬季清单](policies/michigan_winter/) 中，EECS 280 实验和 MATH 115 讲座分属不同工作日，主考时间却可能重合。[Illinois 秋季课表](provenance/illinois_finals/) 展示另一种情况，改考后原有的周四课程仍然撞时。两份记录分列已知时间、未确认信息和假设选择。

### 改变初始排课能否避免事故损失

[教师负荷和班次数量上界](coordination/FACULTY-CUTS.md)连接到[四种规模下所有合格的事前排法](coordination/ADVANCE.md)。合成双事故在保护未受影响者的前提下，哪怕改变初始排课，受损组恢复率也至多 75%。原始登记名单的实际恢复仍按同一批人单独报告。

### 没有既有排班提示时，谁能拿到整份课表

[41 套校历合成回归](coordination/CALENDAR-ROUTING.md)逐校列出实际获配者、换人情况与未达标群体。Illinois 案例中，128 人单独安排均可行，联合安排后只有 72 人完整获配。[五校研讨课资料](provenance/seminar_demand/)解释如何区分第一志愿、多人多次申请和实际拒绝。

### 同样的获配人数可能对应不同的人和安排

[MIT 十年统计与来源索引](provenance/mit_calendar/)可逐行检查 908 个专业登记汇总、554 个独立代码核对项及 9 个年度的师资分类。[60 组方案变动对照](coordination/PHYSICAL-CHANGES.md)分别计算时刻、教师、教室、班级和同学的变化，17 组缺少可比较的完整方案，保留为空。

### 缺一个学分和缺一门课分别怎么查

[Boston University](catalogs/pathways/bu_calendar/)列出 33 份示例路径，按学期重加学分，保留一处 127 与 128 的差异。[合成校历诊断](coordination/CALENDAR-DIAGNOSIS.md)再从每个人的原始请求解释，为什么即便已选到部分课，仍不能算完整获配。

### 同一时段最多能容纳多少登记权重

[五环例子与两套整数核验](ithaca/WEIGHT-METHOD.md)阐明局部冲突如何排除过少的时段，以及何时只能留下未决判断。

### 在总人数相同的条件下，哪些人可能失去原有安排

[合成分组协议](coordination/conditional-groups-protocol.json)分别考查未发布分配、原完整获配者全保护、保留每项原选课及个人负荷限制。每项独立计算，禁止将不同课表的最优值相加。

### 时段下界和目录身份核对

[Cornell 的 16 项整数检查](ithaca/WEIGHTS.md)把历史本科编码档抽象时段区间收紧到 16–21。[目录第十六版](catalogs/pathways/recovery/)区分新找到的 1 项现行和 3 项旧版培养依据。跨版资料关联 4,327 个原始编号，附四年课号示例的仅 612 个。

### 如果把名额交给另一位学生

[同一组合成需求的权益实验](coordination/CONDITIONAL-GROUPS.md)记录每个分组的单独上限、要改变谁的原获配及个人负荷后果。[圣母大学一年级研讨课](provenance/notre_dame_moreau/)另列校方发布的 122 个班、活动日期冲突和转学例外。

### 原课表内能否减少空档

[不变更选课、人员、房间和授课日期的对照](coordination/PROTECTED-CLOCKS.md)保留全部 8 项合成试验。最大一档的联排课表减少 4,525,500 人分钟空档，7,400 名学生受益，教师的早课人次减少 203。双方负荷峰值与高强度连堂次数均无改善。

### 不同校历下师生负荷的权衡

[三套权重的同菜单对照](coordination/calendar-comfort-protocol.json)保留原学生分班与每位教师工作总量，可改动日期、时刻、房间或合格师资组合。三种权重共享同一可行集合。只有双方全体和共同活跃人群的峰值 P95 同时严格改善，才能计入主要舒适度目标。

### 同一人遇到多次冲突时如何计数

[完整分区搜索](ithaca/CLUSTER-METHOD.md)先对照每位历史登记者是否出现过冲突，再比较重复冲突和整个时段的并发负荷。先前记录保留不变，全部 16 组研究独立进行。

### 平均通勤时间不变时，谁的通勤更久

[逐人对照三份被否决的合成方案](coordination/CALENDAR-COMFORT-VETOES.md)，每份均有 32 人通勤增加、32 人减少。即使总分钟数相同，个人保护仍会生效。[41 种校历和三组权重](coordination/CALENDAR-COMFORT.md)保留了原始未完整获配样本和全部搜索结果。

### 看得见每门课的请求总数，能否确认有多少人选齐了课

[UC Irvine 四个时间点](provenance/request_supply/IRVINE.md)对照原始列和跨列组。[20 人反例](provenance/request_supply/COUNTEREXAMPLE.md)显示，同样的公开计数可以同时兼容过线与未过线的两种原始需求。

### 历史登记完整图的上界

[同一批人员逐项复算](ithaca/CLUSTERS.md)保留每档时段数的获益与损失。联合档找到 28 时段完整分隔方案，本科编码档找到 20 时段方案。各少一个时段的候选都还剩两人冲突，尚无证据说明少一个时段一定不可行。

### 录取评阅者可以怎样检查一个算例

[打开图文案例](../showcase/rights/)或下载[离线交互页](../showcase/rights/index.html)选择校历、分组和保护条件。两份方案都让 72 人选齐课，其中 32 人失去原有完整分配，另有 32 人取得完整分配。样本全部为合成数据。

### 填过志愿的人能否找齐

[逐校来源与缺口](provenance/request_supply/)说明 41 所学校在请求、候补、资格、授权、容量和联选环节公开了哪些信息。MIT 的两个首选可以各带两个备选。把六个选项都当成六个必选，或把候补通知当成最终占座，都会改变验收结果。

### 四所大学的新闻传播学院

[统计与核对过程](census/teaching_load/)和[五张筛选表](census/teaching_load/journalism-teaching.xlsx)分别列专业登记数、职称、课程与班次数。UNC 两列可见人数比公布总数少 21 和 23，均保留原值。职称人数不等于本科授课人数。

### 零获配和完整获配需要同时报告

[Dartmouth 个案](provenance/request_supply/DARTMOUTH.md)与[公开数据集筛选记录](provenance/request_supply/DATASETS.md)区分课程志愿录取、完整课表和校级可行率。公开检索仅找到相关的局部观察，缺少对目标学校和当期全体请求的核验。

### 教室突发停用的替换条件

[Moody 设施实验](longhorn/INTERRUPTION_METHOD.md)先冻结可替换教室与复查规则。两份公开说明有出入的教室继续计入损失。真正可用的房间、跨楼通勤和学生恢复情况仍需核验。

### 停课后还有多少活动能原时开课

[123 个设施停用事件](longhorn/INTERRUPTION.md)分三种方案重排。允许跨楼的 8 个高恢复单元全是单室停用，最大受损分母 14。整楼停用仍然有明显缺口，且一项超时。这里衡量的是教学活动，未测个人完整课表。

### 同一个人是否又多等了 90 分钟

[Austin 逐人对照](longhorn/neuro_follow/)冻结原时刻、可用班次和每个人的完整获配状态。先保护峰值和相邻长课，再比较空档、午餐、连续时间、早晚课及跨楼变化。另行检查假设净名额的必要条件和同时排下的见证。

### 讲座改时会碰到哪些其他教学任务

[Berkeley 经济学实验](berkeley/linked_followup/DESIGN.md)让同一讨论班内所有人共享一个时刻。空班保留场地，其他院系有记录的占用也保留。授课标签相同可能提示跨楼冲突，是否对应同一位教师仍有待校方确认。

### 减少长空档会不会增加跨楼次数

[Austin 两种学生保护方案](longhorn/neuro_follow/RESULTS.md)比较八项指标和两套基准。八项保护时，完整获配组的学期平均长空档从 82.62 降至 44.56。若只保留三项保护，长空档还会减少，但 1,406 个配对人次的跨楼次数增加。固定的每组净名额均为假设。

### 同样多的人拿齐课，谁需要改动

[Berkeley 经济学联动改时](berkeley/linked_followup/)中，把一门课挪到周一和把另一门课推到晚上都让同样 42 人补齐要求，但改变了不同学生的上课日和空档。原始转场不足、场地冲突和未经确认的教师身份均保留。

### 按年份检查一个专业的证据

[英文展示页](../showcase/)现在支持按当届、历史、未来、限特定届别或年份未知筛选重点条目，查看相关大学的选课规则来源。总览也可离线保存第二个案例。册内数字是不同版本资料的核查结果，全校 95% 尚无法验证。

### 对齐一个学季内的容量、候补和联选代码

[UCI 四份存档](provenance/irvine_term/)覆盖 17 个分组和每期 124 个目录入口。2 月 28 日到 5 月 2 日可按六个字段相互对应的 5,700 条本科班次中，1,005 条容量变过，978 条限制条件变过。过期数量、单向关系和未知候补都不能自动变成可用席位。

### 一场指定讲座会使谁的课表失效

[奥斯汀后续实验的事前规则](longhorn/neuro_follow/events/README.md)将更多考试和到场要求带回上次的排课结果。先冻结原安排，再分别检验只换研讨课、重新选班及使用剩余名额。真实活动票额未知。对活动时段的假设容量计算单独列出。

### 可按日期和科目筛选的尔湾表格

[下载 10 张 Excel 表](provenance/irvine_term/irvine.xlsx) · [筛选示例与复算方法](provenance/irvine_term/METHOD.md#filtering-the-workbook)。同一日期下选择 CSE 会看到两个院系。蓝色课程简称直达当时的官网页面。合班、候补、限制和日期间的变化分别可查。表中不含任何学生的选课单。

### 哪些信息会影响学生选课

[Berkeley 工作量信息实验](provenance/empirical_requests/BERKELEY.md)用原始登记、论文图表和代码清单核对了 61 人的二选一实验。它提示需要区分学分、心理负担、时间和压力。真实上课时间、席位和未录取请求没有在该实验中观测。

### 教师只有十分钟能否换楼

[Berkeley 转场修复规则](berkeley/transfer_followup/DESIGN.md)将同系完整时段交换、单日拆分和其他调动分别处理。假设同一教师在两个楼上课，15 分钟的压力条件无法靠只改讨论班解决。试验保留既有受益人，检查每次交换还需要哪些审批。

### 候补和被拒的人有多少重叠

[UC Berkeley 历史数学课与 UCLA 毕业生问卷](provenance/empirical_requests/ACCESS.md)列出可复算的上下界。2013 年四个数学班的候补合计 136，拒绝记录合计 113。仅凭各栏合计无法确认哪些人后来选上了替代课。UCLA 的毕业生调查单独以对应问题的有效回答为分母。

### 增加考试和活动核查后，谁还能保留原课表

[奥斯汀恢复实验](longhorn/neuro_follow/events/RESULTS.md)保留原 216 组模拟需求。根据后续活动、考试和上课日期资料重新筛选，受影响的 3,416 个获配人次中，652 个在全部个人负荷保护下获救。独立计算的恢复上界也为 652。原未受损者无人失去课程，另有 1,400 个历史空缺首次补齐。

### 转专业的资格会怎样改变可选课程

[39 校历史领域对照以及 BC 和 BU 两份转学院规则](provenance/empirical_requests/ELIGIBILITY.md)分别登记绩点、申请、双重门槛和直录路径。历史政策只说明可能需要核实的资格。[Purdue 的校外计数核查](provenance/empirical_requests/EXTERNAL.md)将首年群体、首六志愿与附录课程计数分开。

### 为什么每个人都找到一个可选班仍会缺三十个位置

[Berkeley 转场实验](berkeley/transfer_followup/)从原 54 份情景出发。以第 53 项为例，360 名学生都能单独找到可选讨论班，合起来却只能使用 11 班共 330 席。另一些安排能保留所有原受益人，但有人更晚下课，教师多出 13 次长空档。

### 剩余名额是否真的可用

[奥斯汀余位实验预注册](longhorn/neuro_follow/residual/)核对 140 个尚无排法的理论位置，分别检验固定全部课表和保护每个人负荷的换班。每个新排法都要通过具体课时、教室和共享席位复核。

### 跨楼冲突中的授课标签是否可靠

[六份学院页面和两份注册记录](berkeley/transfer_followup/PROFILE_CHECK.md)能佐证 ECON 375 与 100A 的课程署名一致。两项负对照分别给出不同和缺失的引用。逐次代课记录与实际步行时间仍然未知。

### 单课的申请与项目的参与有何区别

[Penn 三年的项目数据](provenance/empirical_requests/PENN.md)分开统计申请、参与、年级、目的地和开课次数。2025 年春的一门工程课有 63 次申请和 22 个位置。项目通用问答列出的上限与这门课的报道不同，二者分别保留。

### 140 个纸面位置还能分给谁

[上界复核](longhorn/neuro_follow/residual/RESULTS.md)追踪所有 216 个奥斯汀模拟条件。允许先前补排的学生在自己八项负担均不增加的条件下换班，仍无法再排进一人。看似空出的名额都不在剩余合法路径需要的共享池里。

### 允许原有学生一起换班的限制

[奥斯汀后续比较](longhorn/neuro_follow/mobility/README.md)在整套模拟里保留每位已排学生此前获得的课与八项个人负担上限。新安排必须同时通过班号、教室占用与日期核查，才能计为新增获配。

### 申请人数、志愿和候补变动

[Princeton 和 Stanford](provenance/empirical_requests/SEMINARS.md)的分母核对展示了跨学期重复计数和年级错配的影响。[Chicago 和 Dartmouth](provenance/empirical_requests/ROUNDS.md)的历史记录区分同一志愿的备选班号、排位优先顺序和等候名单的净变化。

### 在不退掉已获课程的前提下补排

[运行与复核](access/README.md)可以重放一个 34 人的合成例子。30 个讲课座位有 5 个指定资格，另须联选实验。补排后仍有 7 人一门也没排上。每份导出可回查原有选课、分组差异和单人负担。

### 三项资源为什么没有留下完整位置

[奥斯汀换班结果与整数证明](longhorn/neuro_follow/mobility/RESULTS.md)复核了 216 个模拟条件。即使全部已排学生都能在个人保障下换班，两个 C S 312 席位池和一个 BIO 311C 同时段上限仍共同阻止新增完整课表。

### 面向读者的三个决策

[直接阅读](../showcase/decisions/)可比较转场时间、恢复课表和预留席位，下载的单个 HTML 也可离线操作。[构建代码和浏览器检查](showcase/decisions/)核对五份公开存档和图文。

### 缺少考试时间会影响哪些课表

[UT Austin 大纲复核](longhorn/neuro_follow/exam_audit/README.md)把 30 个待核班号逐一对应到七个公开链接。微积分和计算机课可能同日考试，前者缺少确切时段，暂无法确认有无实际冲突。

### 操作余位补排和切回原课表

[本地工作台](web/README.md)支持在原班次和已发放课程都保留的条件下补排。前后图表同时显示完整、部分和零门获配。复核包可独立检查增加了哪些机会、谁的负担变化以及哪一组仍然缺课。

### Rice 一学期的注册量

[Fall 2026 注册处报表复核](provenance/rice_term/README.md)区分本科、建筑学本科专业阶段和访学生。4,922 个班号有 1,626 行注册字段为空。逐班计数、跨列合计和名册人数的口径各异，已另查与早期课表能否按班号对应。

### 同一份大纲覆盖多少班号

[UT Austin 的大纲补核](longhorn/neuro_follow/rechecked/README.md)比较两次收集的公开链接与文件指纹。295 个直链只有 141 份不同的文件，明确保留实验分组未知、时段矛盾和候补场次未确认的情况。

### 一次少掉一个时段会影响多少人

[康奈尔四个历史版本与固定合并](../showcase/cornell/)比较直接合并与逐班调整，逐项复核 2,360 对时段。所有历史登记均保留。时间冲突结果不包括尚未观测的请求、资格与真实教学资源。

### 考试不能从常规上课时间直接推定

[逐班号复查](longhorn/neuro_follow/assessments/README.md)分开了同日密集考试、自选重考重叠、日期待定和讲座要求。旧模拟中达到算术线的四个条件也有生物考试时段尚未确认。

### UT Austin · 怎样理解考试资料不全时的结果

[固定 216 个条件的上下界](longhorn/neuro_follow/readiness/README.md)保留 12,960 个模拟请求位置。旧安排的 2,884 个完整位置中，784 个已知三门正常考试时段相容，但同一天两场仅相隔半小时。另有 2,100 个位置缺至少一门时段。若还要求保留一次自选重考，242 个位置出现明确冲突。各列独立计算，所有完整义务仍待核。
