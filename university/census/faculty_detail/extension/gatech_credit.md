# Georgia Tech 的课程层级与学分量

[USG 学分报告](https://www.usg.edu/research/credit-hours/) 中的 Georgia Institute of Technology 行与院校分表提供按预算学科组和课程教学等级联合分类的学分量。依据 [ADC 2026 年 12 月口径](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/ADC-Functional-and-Technical-Definitions-of-Derived-Variables.pdf) 第 6–9 页，所报为修读时申报的学分，未限定为最终修得，也没有按学生学籍筛选。浮动学分的课程按申报量计算。纳入时需符合课程、班级场地及注册标记要求。课程教学等级 10、20、21、22 属 Lower，30、31、32 属 Upper，50 及以上属 Grad/Prof。与[学生学籍编号](gatech_standing.md)分开读取。

## 2026 秋首次统计

[分项表第 2 页](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/C1_ADMCE203---Credit-Hours-Generated-by-Budget-Program-Area_20272.pdf)与[独立汇总](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/C1_ADMCE208---Semester-Credit-Hours-Summary_20272.pdf)只覆盖 Census 1 Courses Only。下表为这批课的申报学分量。

| 预算学科组 | Lower | Upper | Grad/Prof | 总量 |
|---|---:|---:|---:|---:|
| 1 | 19,222 | 9,881 | 5,685 | 34,788 |
| 2 | 41,384 | 26,560 | 26,833 | 94,777 |
| 3 | 85,929 | 94,924 | 205,987 | 386,840 |
| 4 | 114 | 0 | 0 | 114 |
| 5 | 0 | 0 | 0 | 0 |
| 预算小计 | 146,649 | 131,365 | 238,505 | 516,519 |
| 另列 Military | 508 | 285 | 0 | 793 |
| 含 Military | 147,157 | 131,650 | 238,505 | 517,312 |

组 1 涵盖人文、社会科学等，组 2 涵盖数学、商学等，组 3 涵盖计算机、工程、自然科学及其他多类课程，组 4 为补习或学习支持，组 5 为医学、牙医及兽医。详情以 ADC 课程分类代码和例外条件为准。组 3 不代表计算机专业。Lower 加 Upper 为 278,014，含第 4 组。不能解释为本科生实际修课量。全校学籍统计与课程统计的人员范围、时点不同，不能推算人均负荷。

## 分期对照

- [2026 财年课程清册第 2 页](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/FY26_ADMCE206---Curriculum-Inventory-Report-by-Budget-Program-Areas.pdf)以 2025 夏、2025 秋、2026 春组成，逐一核对五组的三个课程层级、行合计、列合计及总量。三学期分别为 165,495、513,325、492,124，合计 1,170,944。与[财年总表](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/FY26_ADMCE208---Semester-Credit-Hours-Summary.pdf)相符。预算口径排除 Sponsored、Military。2026 秋在该财年之后。
- [2025 秋 All Courses 总表](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/ADMCE208_20262_all.pdf)与财年表的秋季分项一致。该期的总量比首次统计比较列 511,094.5 多 2,230.5，其中 Lower 多 9，Upper 无差额，Grad/Prof 多 2,221.5。这是两个统计口径的数值之差，不代表已确认的加选或新增课程。不能把 2026 秋首次统计视作 2026 秋整期。
- [matrix(term)](gatech_credit.py) 默认 Fall 2026 Census 1，返回三个课程层级的五组数组、预算合计及可核实时另列的 Military。2026 秋须指明首次统计。credit_level(code) 仅处理已获知的官方课级代码，未分类保留 None。没有学生归属学院、年级交叉、个人课表、师资或课室分配数据。不得以学分总量替代教师工作时长、班额或共同注册人数。
- [JSON](gatech_credit.json) 的 facts 逐表保存原始值，学分数以十进制字符串保留半学分，汇总中的 pct_change 表示百分比变化（例如 1.1 表示增长 1.1%）。controls 对比时使用精确分数。progress_rows() 返回六行有重叠的统计窗口，各期不得相加。

~~~sh
python -B -m university.census.faculty_detail.extension.gatech_credit check
python -B -m university.census.faculty_detail.extension.gatech_credit replay
python -B -m pytest university/census/faculty_detail/extension/test_gatech_credit.py -q
~~~
