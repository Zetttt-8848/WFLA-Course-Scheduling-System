# Brown · CS 同一分母能否成立

[校方课程进展表](https://oir.brown.edu/institutional-data/course-progression) 比较 2024–2026 毕业的本科生。课程视图显示这些学生修过某课后毕业时的专业，不能确定修课时的专业和所在学期。原图隐藏人数小于 5 的专业，本批只读首行 Computer Science。课程名被截断的 CSCI1300 保持缺失，不补看别名。

[专业视图](https://tableau.brown.edu/t/PublicContent/views/CourseProgressionDashboard/ConcentrationView.pdf?:showVizHome=no) 第一屏给出 CS 完成人数 808。[MATH0520 课程视图](https://tableau.brown.edu/t/PublicContent/views/CourseProgressionDashboard/CourseView.pdf?:showVizHome=no&Full%20Course%20Name%20for%20Report=MATH0520%20--%20Linear%20Algebra) 和专业视图该课 CS 人数均为 645，课程视图的 CS 修读率为 62%。645÷808 约为 79.83%。经逐一重读，13 门课的两图人数均一致，13 个百分数均与人数除以 808 不符。

给定两图匹配人数 n 与显示整数百分比 p，若按最近整数显示，允许临界时向任意方向舍入，则潜在整数分母 d 需满足 d≥n 且 |200n−2pd|≤d。所有行的必要范围交集为 [1037,1046]，这里只用它排除 808。尚未确认两图百分比、人员去重、学届及重复选课处理是否同口径，不能把该范围当作已知毕业人数。没有据此估计任意课程对的共同选课量或下界。

```
python -B -m university.census.faculty_detail.extension.brown_overlap check
python -B -m university.census.faculty_detail.extension.brown_overlap replay
python -B -m university.census.faculty_detail.extension.brown_progression replay
python -B -m pytest university/census/faculty_detail/extension/test_brown_overlap.py -q
```

前两条分别离线验证和重新获取 13 份课程视图 PDF，与冻结的 `brown_progression.json` 专业视图及其摘要核对。第三条另行刷新复核旧批次来源，命令不覆写快照。每份变化的 Tableau 原件与选定单元的 SHA-256 分列。
