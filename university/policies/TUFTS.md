# Tufts 计算机科学课表、条件资格与日期核查

2026-12-20 检查[院系 Fall 2026 课程表](https://www.cs.tufts.edu/schedules/fall2026)的全部 80 个班别，涉及 53 个课号。79 个班有完整钟点，3 个班拆成两段，共 82 个时段。CS 14-01 只有星期五，留空起止。省略上下午的钟点按昼间解释，带 p 的按下午处理。12 个 M1 班注明在线，使用自己的注册限制。课程时间行、开放渠道和个人资格须分别解释。

## 用一门课检查校历

CS 118-01，周一与周三 16:30–17:45，2026-09-09 至 2026-12-14。相同时间范围下有三种计数。

| 依据 | 次数 | 核查结果 |
|---|---:|---|
| 首版[学期日期](https://students.tufts.edu/family-engagement/about/important-dates)套用例行星期 | 27 | 仅扣除该版已核实的感恩节放假 |
| [University College 该班页面](https://universitycollege.tufts.edu/courses/browse/cloud-computing) | 25 | 同校区班号，列出讲课、学分、起止、时间、课次数。本科与研究生两类学分。页面的关闭状态仅适用于此渠道 |
| [CS 118 秋季教学进度](https://www.cs.tufts.edu/comp/118/schedule.html) | 26 | L1–L26 含课堂测验和项目。去掉 10/12、11/11，11/25 已在首版放假范围。11/10 周二按周三课表，补入 L18 |

`calendar_check()` 重建三个计数及可查的日期集合差。只用课程进度的编号条目，不把作业截止和期末考试当作常规课。注册页没有逐次日期，不能断定它少了哪一天。校内其他课程是否同样换日需单独核查。此例反映资料口径差异，不说明真实出勤或授课完成情况。

## 资格与组件

[规则表](tufts-rules.json)将课表中明确标为 Enrollment Reqs 的 53 个班归为 37 组。50 班有可按标签核对的条件，CS 123-01、133-01、291-02 的措辞或分组有歧义，转人工。其他 27 班只表示没有这一栏，仍可能另有先修、同意、受众或优先条件。按[过去五年的本科课号表](https://www.cs.tufts.edu/t/courses/description/undergraduate)能找到 72 个班的基础课号，含在线班和可变专题，不能据此认定本季本科资格。按课号组去重也不代表教学内容完全相同。

- `paths` 最外层任一路径。每条路径的各组均须满足，每组至少提供一个标签。例 CS 11-01 既要先修也要符合群体。CS 11-M1 另查在线项目。标签是匿名测试条件，未传入的条件算作未知。只推导 B+ 达到 C− 线和达到成绩线表示修过相应课程。年级、专业和学院不自动互推，调用者需提供自洽的标签。路径通过也不会标注可录取。
- EN 1-18 在系表中要求二选一实验课及额外同修。系表对文理学院列出 ACL 13 路径，[工程学院说明](https://sites.tufts.edu/soefirstyear/en1/en1-fall-2026/)突出 EN 3。工程学院公开检索索引还出现过 18A、18B 的不同写法和四个实验编号。保留备查，不把 18B 的选项合入 18。实验截止钟点未知。通过该课取得 CS 11 安置时需另查系表中 CS 10 或 ES 2 的例外。
- [CS 11 大纲](https://www.cs.tufts.edu/comp/11/syllabus/syllabus.html)与 [CS 15 课程管理说明](https://www.cs.tufts.edu/comp/15/policy/admin.html)有实验课义务。CS 11 的两套时刻与系表面授班吻合，但大纲本身未标年份。CS 15 另有[当期课程进度](https://www.cs.tufts.edu/comp/15/schedule/schedule.html)。没有完整实验班时间和关联表，不生成完整可选组合。
- CS 250 三个班的增退选和撤课期限各不相同，不能用作授课边界。四组场地与星期钟点重合，包括 Eaton Hall 201 的六条。短学段、跨列、同堂和真实冲突未区分，故不推断双占或相加席位。

## 离线复核

```bash
python -m university.policies.tufts
python -m pytest university/policies/test_tufts.py -q
```

```python
from university.policies.tufts import meetings, review, progress_rows, calendar_check
print(review("CS 11-01", ["CS10", "soe_undergraduate"]))
print(review("CS 11-M1", ["CS10", "soe_undergraduate"]))
print(calendar_check())
print(list(progress_rows()))
```

联网复采院系表、本科课号与逐次课程进度可运行 `python -m university.policies.tufts_source 新文件.json`，需 requests 和 beautifulsoup4。保留系表规则字段的校验值用于识别改动。资格解释、工程学院和 University College 的公开索引需另核。更新时创建新版本，避免覆盖旧资料。
