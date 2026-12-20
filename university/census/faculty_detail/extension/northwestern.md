# Northwestern · 学院间选课人次及经济系学季负荷

## 学生所属学院 × 开课学院

[Data Book v58 表 4.01](https://www.northwestern.edu/provost/about/ir/data-book/v58/t4.01-school-cross-registrations.pdf) 两页均限 2024–25 Evanston 本科生，双重学籍按源表单计。原表行是开课学院，列是学生所属学院。六个学院顺序见 `schools`。仅将第 2 页一处 Communicaiton 规范为 Communication。两页 36 格读数要求完全相同，另逐格以第 1 页列合计、第 2 页行合计复算 72 个百分数，允许四舍五入误差 0.05 个百分点。

`facts.cross.counts` 合计 113,235 选课人次，同院 80,236、跨院 32,999。McCormick 学生修 Weinberg 课程 9,366 人次，占 McCormick 归属学生选课量 28,614 的 32.7%，占 Weinberg 开课承接量的 13.8%。相反方向是 4,085 人次。跨学院需求可作为全学年分布约束，不能据此统计独立人数或断定一个人同时选了哪两门课。

## 经济系

[经济系本科教学报告](https://economics.northwestern.edu/docs/people/faculty/undergraduate-enrollments.pdf) 署期 2026-03-03，页 5 每学季按原课号取一对整数 `[enrollment, offerings]`。覆盖五学年共 15 个学季，每季七个课号及一项 Field 选修合计。页 4 的 Field 开设数和平均规模另作复核。保留源表明确的零，未列条目不补零。秋冬 101 和春 159 归入全学年表 1XX。每季与每学年人次逐项对平，开设数由原行相加。

|学年|选课人次|开设数|
|---|---:|---:|
|2021–22|5,043|78|
|2022–23|4,858|75|
|2023–24|4,716|76|
|2024–25|5,033|82|
|2025–26|5,125|71|

最后一年秋、冬、春分别为 1,623、1,809、1,693 人次。2026 春观察于常规注册结束，往年春季记录于退课截止。页 1 的全年预测 5,030 单独保留，与当前观察相差 95 人次。不可当作最终修课数、运作容量或教师工作时数。两张表分母不同，未将经济系数字从跨院矩阵中扣除或推断单班名单。

## 复核

```
python -B -m university.census.faculty_detail.extension.northwestern check
python -B -m university.census.faculty_detail.extension.northwestern replay
python -B -m pytest university/census/faculty_detail/extension/test_northwestern.py -q
```

`northwestern.json` 分别固定原 PDF 和所选数字的 SHA-256。离线复核不需原件，联网重读需 PyMuPDF。原站可能以同一 URL 更新报告。学年、版式或所选值发生改变时应另行保存新版本。
