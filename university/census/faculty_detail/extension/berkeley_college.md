# Berkeley Engineering 2026 秋专业归属与人数

[工程学院 Facts and figures](https://engineering.berkeley.edu/about/facts-and-figures/) 的 Enrollment: Fall 2026 区域同时给出学院人数与两张专业饼图，页面明确提醒有重复归属。仅解析公开图例中标签与提示框数值，不执行网页脚本。与 [EECS 班级统计](berkeley_eecs.md) 同为 2026 秋，统计日与课表发布时间未必相同。

|原图|分项数|成员记录和|公布人数|差额|
|---|---:|---:|---:|---:|
|container-ugrad2 本科|12|4,328|4,268|+60|
|container-grad2 研究生|11|2,371|2,368|+3|

本科 EECS 1,373，ECE 156，未定专业 80。另两大专业为机械 819、土木 512。不得将专业成员和当作唯一学生数，不把 +60 均分回专业，也不把其解释成有 60 名双专业学生。未申报标签和模拟中记录缺失的标签分开保存。低阶或高阶课程代码均不能指明修课人学籍。本学院人数不涵盖其他学院可能修读 EECS 课程者。

- `panel()` 默认本科，`panel("graduate")` 独立研究生。人数相加 6,636 与 container-enroll 2026 年全院学生柱形一致。年度柱形只取 2023–2026，不作各等级秋季拆分。
- `bounds(["EECS", "ECE"])` 假设每个项目内部按人去重，且项目学生属于所列学院总体，则两项目合并人数在 1,373 至 1,529 之间。再设所有人至少出现一次，传 `assume_exhaustive=True` 得 1,469 至 1,529。后一界由总人数减去所选项目以外的记录和得到。两界都只是附条件的必要范围，不能作为实际交叉人数、特定班次资格或同修率。
- `compare([(["EECS"], 10), (["EECS", "ECE"], 2), ([], 1)])` 输入互斥的合成人口格。按人计一遍规模，按标签计各项目，空集合计入模拟缺失，逐项输出模拟减校表的有符号差额。示例和小测中假定的重叠数均用于验证算法，不是观测。没有个体数据。
- `faculty()` 读取 container-faculty 2026 年教师 260 人。页面另一表未单列时点，ladder-rank 248 和 teaching faculty (LSOE) 12，和为 260。对齐不能证实教师实际授课、课时、可排班或 FTE。
- 另核 2025–26 学年学士学位栏目，公布 1,156，14 行和 1,183，差 +27。原因未证实。单列为相邻学年授予量，不作为在读专业边缘。
- `progress_rows()` 分别按秋期、年份、学年报告。未取受限页面、教师身份、个体学分或共选名单。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_college check
python -B -m university.census.faculty_detail.extension.berkeley_college replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_college.py
```

在线重读需 BeautifulSoup。页面动态元素可改变原始字节，仅当选定值与复核条件保持一致时接受。
