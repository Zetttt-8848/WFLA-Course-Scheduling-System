# 两校秋季院系课表与注册限制

2026-12-20 采集。Dartmouth 与 UCLA 的原始资料适用范围不同，分校报告。两个目录都没有逐班的起止日期、注册上限、当前余位和个人资格。下列行数按院系表中的原始行计，不推定每行都能独立选择。

## Dartmouth

[工程学院课表](https://engineering.dartmouth.edu/courses/schedules) Fall 2026 栏共 89 行、84 个代码。以课程详情链接和[本科目录](https://engineering.dartmouth.edu/courses/undergraduate)标签逐条匹配，39 行可在本科目录找到，其中 33 行有时刻和地点。其他条目不能推定只限研究生。保留原始行号，不编造 section 或注册号。ENGS 89 在同一教室有 10A 和 2A 两条，不擅自判断是否任选或两次都到。

53 行使用[校方周课时图](https://dartmouth.smartcatalogiq.com/current/orc/instruction/weekly-schedule-diagram/)，14 行给出非标准时刻，22 行仅写另行安排或限在线学生。54 行有对应 X-hour。其中 53 行按图解码，ENGM 387 直接列出。X-hour 依据[教师手册](https://fas.dartmouth.edu/sites/fas/files/2025-09/FacultyHandbook%202025%20September%20final.pdf)可能有多种用途，单独存放，未计为每周必到。现场容量及准确教学日期缺失。

* 本科目录列出的跨列关系为 ENGS 32 对 PHYS 048、50 对 COSC 050、91 对 COSC 071、92 对 PHYS 070。需核查另一院系当期是否同步开班，不能据此直接合并座位。
* 六行先修项能解析为明确的全满足列表。另有 ENGS 20、56 等允许部分同修。ENGS 86、87、88 有专业年级和审批要求。ENGG 99 要求已获 BE 项目录取、尚余 2 至 9 门课并取得任课教师许可。BE 本身不能代替所有工程专业的毕业年级资格。
* [ENGS 89](https://engineering.dartmouth.edu/courses/engs89) 与 90 需要连续两学期修读。程序提示复核下一学期，不能从秋季时段断言下一学期有名额。

## UCLA

[哲学系](https://philosophy.ucla.edu/courses-schedule/courses-and-schedules/)链接的[三页秋季上课表](https://philosophy.ucla.edu/wp-content/uploads/2026/10/26FALL-SOC.pdf)有 82 行。[CS 31 教学大纲](https://web.cs.ucla.edu/classes/fall26/cs31/syllabus.html)再列 2 个讲课与 8 个讨论班，钟点未标上午、下午，按白天授课解释并保留原文。与历史样例重合时请优先使用本批，不相加。92 行中 83 行落在[官方本科编号段](https://registrar.ucla.edu/academics/course-descriptions/course-numbering-and-description-guide)，此标记只说明课程目录层次。

83 行可匹配[注册处公共教室清单](https://registrar.ucla.edu/faculty-staff/classrooms-and-scheduling/general-assignment-classroom-inventory)。另一行是 [Mong Learning Center](https://www.matserv.ucla.edu/e6-mong/) 的 250 席。剩余八行无已核容量。课程人数上限始终留空。

按[校方定义](https://www.adminpolicies.ucla.edu/APP/Number/870.0)，讨论或实验通常属于附加组件。60 条讨论班可按代码前缀找到候选讲课。10 条所涉课程有两节讲课。这些仅供人工核查，`verified_link` 均为空。CS 31 的 1E 与 2C 同列周五 12:00–13:50、PUB AFF 2270，不能直接判定为重复、合班或冲突。

[化学系选课指南](https://www.chemistry.ucla.edu/undergraduate/enrollment/)明确选讨论或实验班会自动注册讲课。此机制限本系，不推广到上面两个系。[秋季规则表](https://www.chemistry.ucla.edu/wp-content/uploads/2026/06/Fall-2026-Enrollment-Rules.pdf)分批解除专业限制，并设新生限制窗口。例如 CHEM 153A 的系内专业限制在 6 月 25 日解除，7 月 2 日起另有限制，至 9 月 15 日早上 8 时。未明确时分的边界当天返回待核。第 14 系列部分课程的外部专业名单未提取，代码要求显式给出是否在名单内或返回未知。没有把未列入名单解释为永远不能选。

## 使用及复现

```python
from datetime import datetime
from university.policies.quarter import meetings, review_chem, review_eng
print(review_eng("ENGG 99", standing="be", remaining_be=10, permission=True)["checks"])
print(review_chem("153A", datetime(2026, 9, 15, 7, 59), new_student=False)["checks"])
print([(r["course"], r["x_hour"]) for r in meetings("dartmouth.edu")
       if r["undergraduate"] and r["x_hour"]])
```

日期按校园当地时钟，接口只接受匿名假设条件。检查结果为空也不代表正式资格。开放名单、授权、容量和实际上课安排须分别查验。

```bash
python -m university.policies.quarter
python -m pytest university/policies/test_quarter.py -q
# 可选重采需 beautifulsoup4 与 PyMuPDF
python -m university.policies.quarter_sources dartmouth.edu --dest tmp/quarter-new
python -m university.policies.quarter_sources ucla.edu --dest tmp/quarter-new
```

抽取器只写必要事实、响应摘要、网址和版本，不保留原件、教师字段和个体信息。日期、目录规则和时段映射为人工核对的 `quarter-fall/rules.json`，重采时需另行核对。
