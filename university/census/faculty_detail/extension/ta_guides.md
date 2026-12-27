# 本科助教的有薪任务、学分与培训时间

两条独立的一般性规则，无当期实际工时、岗位数量、课程清单或个人资格。不得由这些数字估计现有可调人员，也不能以课时或学分之和直接当作教室占用。

## Wake Forest 经济系

[本科助教职位页](https://economics.wfu.edu/students/teaching-assistant/)未署学期，岗位开始前须已修完所负责的课程，优先经济学主修或辅修学生。每周有薪任务至多 4 小时，包括为学生答疑。若以前修课的教师和分配的教师不同，系里强烈建议随堂听课，这部分时间未计入 4 小时。不能直接把 4 小时作为包含听课在内的时间冲突上限。秋季申请次年春季岗位，春季申请下一秋季岗位。

## Emory College

[本科助教规则](https://oue.college.emory.edu/faculty-resources/policies/undergrad-ta.pdf) 第 2–3 页，批准日期 2022 年 4 月 22 日。未据此确认 2026 年新增岗位或制度变化。助教可以协助考试，不能独自监考。同一学期不能兼得助教工作报酬与其学分。下列区间为通常工作量或授予建议。

| 形式 | 每周小时 | 口径 |
|---|---:|---|
| 按小时支付 | 2–8 | 通常工作量 |
| 按学期支付 | 4–8 | 通常工作量 |
| 学分 | 约 3–4 | 应授 1 学分，S/U |
| 学分 | 约 6–8 | 可授 2 学分，S/U |

学分建议计入培训和带教任务，没有在未给定的小时段内插值。代码保留 should 与 may 之别。两校均不读取申请表。

`rows()` 每校一行。`progress_rows()` 只给出参考状态。在线复读用 BeautifulSoup 和 PyMuPDF，离线检查用标准库。

```powershell
python -B -m university.census.faculty_detail.extension.ta_guides check
python -B -m university.census.faculty_detail.extension.ta_guides replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_ta_guides.py
```
