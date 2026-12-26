# UC San Diego 考试怎样改变两门课的时间检查

2026-12-26 复核，2026 秋季。[P50](TORREY_MATH.md) 中 324 种常规时间齐备的数学候选组合来自课号、组号和组件前缀。每种取一个主要组件和每类可见配套各一个。另有 9 种有缺项。未取得 TSS 授权联选表、报名意向、考勤与座位。以下是两门不同课程的候选组合计数，不是学生数或正式排课通过率。

## 只加期中时段

`option_pairs` 穷举不同课号的无序对，共 49,828 对。按学校当地时间的左闭右开区间与实际投影日期相交检查。7,535 对先被常规组件标记，每种期中假设再从其余 42,293 对开始计。只用系表中有 MI 标志的课外时间作追加检查，反复相交只标记一次。课内考试已有授课时间，未重复计算。期末、测试中心实际预约与未查明时刻的活动都不在这个筛选里。

| 假设 | MI 班日 | 新增期中与组件相交 | 新增两期中相交 | 新增合计 | 未检出相交 |
|---|---:|---:|---:|---:|---:|
| `department` 按系表预留时间 | 50 | 1,075 | 844 | 1,919 | 40,374 |
| `ttc_pending` 10A 个别预约时间待定 | 42 | 797 | 96 | 893 | 41,400 |
| `course_windows` 再把 142A 按课程日历改为一小时 | 42 | 797 | 96 | 893 | 41,400 |

三行互为对照。第二行变化 1,026 对来自 [10A 的预约证据](TORREY_TESTING.md)，表示冲突依赖待定预约时刻。不能解释为多出可选座位。第三行按 [142A](TORREY_CLASSES.md) 统一课程页把 21:20 改为 21:00，仍包含需复查组号的一班。此例计数未变。三种假设下没有新增对同时命中两类标记。

`overlaps` 另按班号与日期提供原子记录。第一行有 396 条 MI 与组件、28 条 MI 与 MI，去掉日期后共 228 个不同 ID 对。后两行均为 292、12 条，去掉日期后为 160 对。这些 ID 对可在多个选课组合中重复出现。比如系表 [10C 的 00001559](https://math.ucsd.edu/sites/math.ucsd.edu/files/uploads/students/undergraduate/schedule-of-classes/FA26-MATH-Undergrad-Courses-10-21-26.pdf) 与 142A 的 00001806 在 10 月 22 日及 11 月 19 日均于 20:00–20:50 相交。跨两次考试仍为同一班号对。

## 独立核对期末

[2026–27 校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html)列 12 月 5–12 日考试。按 [12 月 18 日更新的秋季常规模板](https://blink.ucsd.edu/instructors/academic-info/exams/schedule.html)，只为完整匹配 MWF、TuTh 和表中起点的课给出模板。更新在考试季之后，模板不指定年份，周六在该期间出现两次，候选日期两者都保留。不能依据模板给实际课程补钟点或安排房间。

[6 门数学](TORREY_CLASSES.md)与[3 门计算机](SAN_DIEGO.md)课程的独立资料以 `examples()` 提供，共 11 个讲课键。获准使用完整 P50 本地数据时，`final_review(path)` 核验 75 个未撤销数学讲课键及 3 个 CSE 键。此处包含 MATH 152 有钟点但场地待定的讲授。上述 11 键已包含在 78 内。

| 类别 | 讲课键 | 处理 |
|---|---:|---|
| 只有模板 | 60 | 无逐班期末证据 |
| 10A、10B | 7 | TTC 个别预约，不固定为同场 |
| 比对时刻一致 | 5 | 包括 184 依据三小时跨度解释的时刻 |
| 仅核对日期一致 | 2 | 100A、104A 的期末午别未定 |
| 日期不同 | 3 | 142A 统一课历列周六 12 月 5 日，模板落在 8 日或 10 日 |
| 无精确模板 | 1 | CSE 152A 周一、三，不能直接按一三五 |

[Academic Senate 2026-02-23 修订](https://senate.ucsd.edu/operating-procedures/educational-policies/courses/epc-policies-on-courses/policy-exams-including-midterms-final-exams-and-religious-accommodations-for-exams/)规定学生不能以自己选的课程考试撞期要求当然调时。期末形式可含论文或项目，非实验课考试最多 3 小时。统一改时涉及 UGC 同意及原时段等效安排，TTC 可采用不同时间。[校内说明](https://blink.ucsd.edu/instructors/academic-info/exams/about.html)提到同日三场可申请另排，教师无必须同意的义务。说明页仍用旧委员会名称，以较新的 Senate 原文为准。[期末职责](https://blink.ucsd.edu/instructors/academic-info/exams/responsibilities.html)提示选课时核查同日多场，本文未将其一概作为时间重叠。

```python
from university.policies import torrey_exams as exams
print(exams.summary())
path = "tmp/math-rows.csv"  # 仅使用已获准且通过 P50 摘要的投影
print(exams.audit(path))
first = next(p for p in exams.option_pairs(path, mode="department") if p["extra_flag"])
list(exams.overlaps(path, mode="course_windows"))
list(exams.final_review(path))
```

```powershell
python -B -m university.policies.torrey_exams
$env:WFLA_UCSD_MATH_CSV = (Resolve-Path tmp/math-rows.csv).Path
python -B -m university.policies.torrey_exams --csv $env:WFLA_UCSD_MATH_CSV
python -B -m pytest -q university/policies/test_torrey_exams.py
```
