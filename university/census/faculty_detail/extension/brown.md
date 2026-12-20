# Brown 按学生层次统计的修课人次

[Brown 课程年报](https://oir.brown.edu/institutional-data/factbooks/courses)的公开统计视图按 2016–17 至 2025–26 学年显示。固定 Primary Meeting、Fall & Spring，分别将 Student Level 设为 All、Undergraduate、Graduate。核对每个 PDF 的实际筛选状态、年度列、图示总数。2020–21 依校方说明还把 2021 夏季并入春季。

| 2025–26 学年 | 本科生修课人次 | 研究生修课人次 | 合计人次 | 所有层次的不同 CRN |
|---|---:|---:|---:|---:|
| 人文 | 12,658 | 1,150 | 13,808 | 1,016 |
| 生命及医学科学 | 8,300 | 4,606 | 12,906 | 405 |
| 自然科学与数理学科 | 19,991 | 4,234 | 24,225 | 602 |
| 社会科学 | 15,265 | 2,099 | 17,364 | 649 |
| 校级报告 | 56,214 | 12,089 | 68,303 | 2,671 |

每年分别核对学生层次之和。最近一年还逐分部核对、按层次对齐校级结果。本科生选修的各种层次课程均纳入相应人数口径。每次选课计一项，无法推出独立学生人数、学分或共同选课组合。

课程张数另从 Counts 页取相同季节、Primary Meeting、全部课程级别。校方按不同课程参考号 CRN 统计。该视图说明排除实验、会议、Alpert 医学院及专业学院等范围，未按学生身份拆分。每年四个分部均核对 CSV 计数占校级 CRN 数的百分比，允许末位舍入。前九年分部合计与校级相同，2025–26 分部合计 2,672，多 1。同一 CRN 是否跨分部尚不明确，不改写原值。

## 同期独立对照

[Brown CDS](https://oir.brown.edu/institutional-data/common-data-set) 的 2025 秋 I3 主班七档为 420、405、144、59、53、102、59，合计 1,242 班，PDF 与 CSV 逐格相符。没有可读的附属班表。I1 教学人员全职 1,024、兼职 61，合计 1,085 人。这两项属于全校统计，不能据此判断实际承担本科课程的教师人数，也不能把秋季 I3 与两季 CRN 视为同一集合。

## 数据字典和复跑

- `facts` 的三个学生层次和 `course_counts` 都含十年序列 `year_totals` 及最近学年四分部与校级的 `latest`。顺序见 `course_years`。分部 CSV 的 `divisions` 保留原始计数和 0 到 100 的百分数文本。
- `cds` 和 `bands` 对应 CDS 两个导出件。I3 端点界的解释见 [MIT 同类数据](mit_classes.md)。`controls` 保留各年度分部差异。七个来源的 URL、时间、文件及选值哈希见 `sources`。
- 本地核验数字不联网。在线重读需 PyMuPDF。仪表板滚动更新导致列或口径发生改变时停止。

```sh
python -m university.census.faculty_detail.extension.brown check
python -m university.census.faculty_detail.extension.brown replay
python -m pytest university/census/faculty_detail/extension/test_brown.py
```
