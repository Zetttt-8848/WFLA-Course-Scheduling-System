# UW–Madison 2026 秋学籍等级与注册学分的联合分布

[注册处公开报告](https://registrar.wisc.edu/enrollment-reports/)中 [Distribution of Credits](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits) 的默认选择为 Fall 2026-2027、Academic Level、全校。按[统计说明](https://search.data.wisc.edu/specifications/27694)，以开课第十天结束为截点，学业计划和人口特征可更新至第四周。学籍等级取决于累计学分。下表横向为该学期注册学分。每格单位为学生人数。

| 学籍等级 | 少于 12 | 12–14 | 15–18 | 19 及以上 | 人数 | 学分标签 × 人数之和 |
|---|---:|---:|---:|---:|---:|---:|
| Freshman | 16 | 2,428 | 1,655 | 3 | 4,102 | 58,137 |
| Sophomore | 65 | 4,359 | 4,602 | 9 | 9,035 | 131,212 |
| Junior | 229 | 4,289 | 6,069 | 35 | 10,622 | 156,082 |
| Senior | 1,308 | 5,578 | 6,376 | 100 | 13,362 | 186,803 |
| 本科合计 | 1,618 | 16,654 | 18,702 | 147 | 37,121 | 532,234 |

[校方独立概况](https://www.wisc.edu/about/facts/)列出的本科人数为 **37,121**，与表中四级之和相同。新入学一年级有 **8,587** 人，学籍为 Freshman 的有 **4,102** 人。两类的交集未知。不能把 4,102 当作所有新生或 FIG 申请者。按校方 12 学分全日制门槛，35,503 名本科生达到门槛。至少 15 学分有 18,849 人，19 学分及以上有 147 人。高负荷记录保留至公开本科表最大的 22 学分，不据此推断普遍许可或现场排课可行性。

## 核验方式

1. [全校 CSV](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits.csv?:showVizHome=no) 含 207 个有值位置，按每个学分值核对各等级之和与合计。研究生 9,096、临床博士 2,649、非学位特殊学生 2,074 及全校 50,940 也与校情页对应。非本科人员不进入本科分布。
2. [仅本科 CSV](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits.csv?:showVizHome=no&Student+Level=Undergraduate) 的 75 个非合计单元逐一比对全校表本科部分，再与 22 个学分档合计核对。没有数据行的组合不造记录。原表的 All 在两种 CSV 中分别为全校和本科小计，不跨表相加。
3. 两份 CSV 都未包含学期字段。另用[公开 PDF](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits.pdf?:showVizHome=no)核对学期、统计轴、全校筛选和完整可见的 0–17 学分各行，共 173 个有值位置。18 学分开始在默认画面被截断，对这些行仅采用 CSV 证据。两次不同年度的试读中，指定上一秋季仍显示当前学期，未建立其他年份。学院筛选的试读数量也未变，故未导入任何学院或专业交叉值。校方动态默认学期改变时重放会失败，需另核版本。

## 仿真对照接口

[rows()](wisconsin_credits.py) 只返回 75 个本科三元组 (academic_level, credits_enrolled, count)。[JSON](wisconsin_credits.json) 保留各表数值、来源、访问日期和摘要。compare(histogram) 对相同定义的匿名计数比较归一化的等级 × 学分联合分布。输入每个组合只列一次，按学生总数各自归一后，对两表支持集并集取绝对差之和的一半。该总变差距离用精确分数字符串表示。参考表未出现的键在比较公开分布时没有质量，不能解释为对后续学期的禁令。

仿真输入未确认学籍或学分者以 None 表示，均留在样本分母，分别报告两类缺失和并集人数。只有发生在该登记截点、可按校方学分口径统计的完整课程集合适合直接核对。不以选课愿望、班次数、已通过课程、在读年限或单个 FIG 组合替代注册学分。本表没有专业、跨院修读、具体课程共选、教师容量、拒绝注册或退选记录。progress_rows() 只报告局部参考证据。

~~~sh
python -B -m university.census.faculty_detail.extension.wisconsin_credits check
python -B -m university.census.faculty_detail.extension.wisconsin_credits replay
python -B -m pytest university/census/faculty_detail/extension/test_wisconsin_credits.py -q
~~~
