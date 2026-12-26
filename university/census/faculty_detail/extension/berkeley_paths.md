# Berkeley 工程本科建议路径和 2026 秋课表的交叉索引

[EECS 与 ECE 学士示例计划](https://eecs.berkeley.edu/resources/undergrads/eecs-2/study-plans/)列有四种专业或联合方向。网页没有为全部示例指定适用招生届别。这里仅把每个建议学年的**秋季**列投到已收集的 [2026 秋当地开课切片](../../../policies/BERKELEY_EXTENSION.md)。原示例不能证明同学期实际选报、注册人数、选课资格或在校日程可行性。

## 来源与筛选

- ECE 与 EECS 各含三种数学起点的四年路径，以及三年、三年半两种示例。另有 EECS/NE、EECS/MSE 两条四年计划。联合方向网页还有关于 2026 秋之后转入的限制，不能按全体开放处理。未将另外的转学路径并入。合计 12 条路径、46 个学年表，秋季非空项目 166 个。JSON 内 `table` 指从 1 起的网页表序，`track`、`year` 为列所属路径和建议学年。三年半路径末尾的 **Year 3.5** 为单独秋季，ECE 表中横分单词按同一项目读取。
- 学分要求来自网页提示。通常每学期至少 12、每学年平均 30，至少两门技术课程按字母评分。例外需个别核实。学位至少 120 单位，R&C 须二年级结束前完成。CS 10 为可选准备课，未擅自和 61A 绑定。课程 GSI 或同列班均不增加学分。
- CS 归为 COMPSCI，EE 归为 ELENG。依[数学系通知](https://math.berkeley.edu/courses/enrollment)，2025 秋起 Math 1A 改为 Math 51，保留 `prior_code_math_1a`。未明示数字的广度、写作、伦理、人社、自由选修等均标为未定。原表 EE 66 与 EE 64 的斜杠、化学的混合写法、物理 5B+BL 的实验代码和 ECE Breath 的文字歧义各自保留，不自动补课。若明确给出 5BL 则记录成同选，EECS 151 与 151LA 或 151LB 两条分支各自保留。
- 部分示例在不同学期有重复、旧号或与常见顺序不同的写法。本模块只读 Fall，不跨春夏纠错。用于课程先修或实际注册须另核 [P64 资格](../../../policies/BERKELEY_REQUIREMENTS.md)、[当季登记](../../../policies/BERKELEY_ENROLLMENT.md) 及学生个人情况。本地索引缺失不说明当季停开。

## 导入

- `plans()` 返回 46 个建议年级栏，每个槽位的 `choices` 为多选一，单分支里的多个具名课同时出现。分支为 None 表示课程尚未具体确定。
- `offerings()` 只取 P66 已收集、日期标签为 2026-fall、有真实 CCN 的班次，按课程和组件去重。只有该课全部已取时段的固定学分一致才赋值。不同组件的 CCN 不据此自由组合。
- `bundles()` 保留所有 70 个备选组合，包括无已知课程者。`known_units` 逐课号只计一次，若为零只表示目前没有可合计值。课号缺失、学分未知、未具体化项目分开，实际学分和实际人数为空。表 25 的 EECS 数学起点为已修 Math 51，建议二年级秋季 MATH 53、COMPSCI 61C、ELENG 64 在 P66 有对应，已知共 12 学分，低阶人社另待选。
- `audit_links()` 在冻结的 P66 上复核到 32 个具名课号中 18 个有记录。25 个学年表至少一项组合含两门已知固定学分课，62 个变体另有未定项目。不同路径、年级和备选没有实测概率，不能计为 70 名学生或用[工院总人数](berkeley_college.md)等比例放大。`progress_rows()` 只登记建议路径来源。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_paths check
python -B -m university.census.faculty_detail.extension.berkeley_paths replay
python -B -c "from university.census.faculty_detail.extension.berkeley_paths import audit_links; print(audit_links())"
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_paths.py
```

官网重读需 BeautifulSoup。P66 交叉用本地已核资料，不访问注册系统。
