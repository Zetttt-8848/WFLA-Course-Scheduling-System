# UCSD 2026 秋季的选课阶段与讲堂容量

2026-12-26 复核。`torrey_enrollment` 是单独的政策筛查，未改变 [P50 数学课表](TORREY_MATH.md)、[P55 测试中心](TORREY_TESTING.md) 或 [CSE 课程](SAN_DIEGO.md)原结果。

## 选课阶段

[TSS 本科说明](https://students.ucsd.edu/academics/enroll/booking-guide.html)给出首轮 11.5 学分，第二轮 19.5，开课首日起 22。候补从第二轮开放，计入总量。超过 22 可从第 1 周周一申请，审批结果未知。[CSE 秋季说明](https://cse.ucsd.edu/undergraduate/fall-2026-undergraduate-course-updates)强调超额例外只适用指定课程，有候补队列的 CSE 课不批超限。课满后即使空出一席，仍需超额审批的学生可能被跳过。

[新生咨询日期](https://advising.ucsd.edu/students/important-dates.html)列出两轮分别从 8 月 31 日与 9 月 4 日开放，个人窗口有别。按[校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html) 9 月 24 日起上课。[Sixth College 公布的 2026–27 截止表](https://www.sixth.ucsd.edu/academics/academics_files/deadline-calendar.pdf#page=1)把常规加课截止列为 10 月 9 日，与第 2 周周五相符。课程仍可另设条件。

- [TSS 的 event package](https://students.ucsd.edu/my-tritonlink/tools/tool-help/booking.html)要求联动组件作为整体登记。`budget` 按课程学分计一次，输入已注册、已候补及一门新申请课程的学分。不直接用于候补转正，以免重复计入申请学分。通过该项检查仍缺少个人修读资格、联选簿和实际可用名额。
- [数学系按学生类别的规则](https://math.ucsd.edu/resources/instructor-resources/student-enrollment-information)把常规 TSS、UCEAP、Extended Studies 的 Concurrent Enrollment、CSU / CCC 的 Cross-Enrollment 区分开。后两者均要求有位。2026 秋季前者走 Kuali，2027 冬季才切为 TEA。后者走申请表，另需注册处同意。常规先修允许待出分，事后复核，特殊情形和任课教师豁免须另查。第 3 至 10 周数学系迟加课需教师同意，不推广至 CSE。
- [数学系本科 FAQ](https://www.math.ucsd.edu/students/undergraduate/faq)提到秋季入门课为新生及转学生保留部分名额，在新生选课前一天释放。低于 28 的上限只是可能放位的信号。常见退课率、当前队长和班级总限额都不能据此推断。

## 超注册敏感性

[数学系教师说明](https://math.ucsd.edu/resources/instructor-resources/student-enrollment-information)允许院系申请相对讲堂名义容量增加最多 10% 登记，数学系要求任课教师直接提出。[注册处 2021-08-11 版指引](https://blink.ucsd.edu/instructors/courses/enrollment/over-enrollment.html)曾区分一次放位和多次放位，要求最迟第 15 个教学日恢复到室容内，无法保证换到大教室。该版仍描述 ISIS。按本季周一至周五校历推算第 15 个教学日为 10 月 14 日，TSS 对应截止日仍待核实。旧指引和截止表依据可读的公开索引核对。

从 P50 逐班核对 [Registrar 教室类型](https://facilities.ucsd.edu/NA/ClassroomAttributes/Default.htm?view=ClassroomAttributes)。76 个 LE 中取消 1、地点待定 1，余下 74 个按讲课逐条计。保留 16 个普通教室的容量，但不给这些班、讨论、实验或其他院系套用讲堂加额。教室表未标适用学期。

| 讲堂匹配口径 | LE / 课号 | 按 LE 累加名义席位 | 假设全部批准且登记满额需回落的数量 | 仍缺室容的 LE |
|---|---:|---:|---:|---:|
| P50 原映射 | 48 / 26 | 11,255 | 1,106 | 10 |
| 另接受 P55 的 LEDDN AUD 候选 | 54 / 28 | 12,551 | 1,232 | 4 |

两行互斥。每班单独对 10% 向下取整，是本实验约定。相同房间分时复用会多次计入，不能加总为校舍存量或学生人数。只为说明临时登记全部兑现时需要减少多少注册或另行调配。未见任一班已获此项批准。任何情景下物理容量都保持原值，注册增量不可充当实到座位。

```python
from university.policies import torrey_enrollment as te

assert te.budget("second", booked=12, waiting=4, request=4)["over_by"] == 0.5
list(te.math_routes())
# 若已有获准、通过 P50 核对的本地数据
rows = list(te.limits("tmp/math-rows.csv"))   # 默认关闭所有假设
scenario = list(te.limits("tmp/math-rows.csv", assume_approval=True, include_leddn=True))
```

```powershell
python -m university.policies.torrey_enrollment
$env:WFLA_UCSD_MATH_CSV = (Resolve-Path tmp/math-rows.csv).Path
python -m university.policies.torrey_enrollment --csv $env:WFLA_UCSD_MATH_CSV
python -m pytest -q university/policies/test_torrey_enrollment.py
```
