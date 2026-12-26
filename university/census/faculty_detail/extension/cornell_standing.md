# 历史专题 · Cornell 1990–2011 秋学院与学籍等级

[校方 IRP 档案目录](https://irp.cornell.edu/university-factbook/factbook-archives/enrollment/undergraduate-enrollment)列出的 Registrar, Registration and SIS Reports。十四份均为单页。1990–2000 取秋季第 3 周，2001 起第 6 周，排除 in absentia。只生成历史学期，不提供 2012 年后人口，不与现行学院、课表或共选研究拼接。

- [全校序列](https://irp.cornell.edu/wp-content/uploads/2024/04/1000178.pdf)与 [Endowed](https://irp.cornell.edu/wp-content/uploads/2024/04/1000180.pdf)、[Contract](https://irp.cornell.edu/wp-content/uploads/2024/04/1000186.pdf) 分部复核。JSON 内每校表以原文件名末三位为键。181–184 为建筑艺术规划、文理、工程、酒店管理，187–189 为农业与生命科学、人类生态、工业与劳动关系。按分部和全校，逐年核对所有七列。每行 First-time Student 独立，随后 Freshman、Sophomore、Junior、Senior、Special 五项合计等于 Registration。
- [185 校内转院分部](https://irp.cornell.edu/wp-content/uploads/2024/04/1000185.pdf) 1990–2009 独立记入 Endowed。2010 起计入承接学院，不插入一行零。Senior 含建筑五年级，无法另拆。2003、2004 年工业与劳动关系 first-time 数分别比 freshman 多 2、5，不能把首次入学状态套为年级。
- [2011 总表](https://irp.cornell.edu/wp-content/uploads/2024/04/1000175.pdf)、[176 分院表](https://irp.cornell.edu/wp-content/uploads/2024/04/1000176.pdf)、[177 分院表](https://irp.cornell.edu/wp-content/uploads/2024/04/1000177.pdf)印明统计日 2011-10-07。176 页脚另有 Oct 2010，照录，以页首学期、来源行及全列对照确认 2011。三表复核低年级 6,876、高年级 7,232、Special 非学位 59，总数 14,167。新外转 516、内转 185、复学 247、校外项目 372、职工学位项目 18 为分开的边缘。内转量没有来源去向交叉，不能作为同时选另一院课程的人数。项目可能重叠，不能另加。原表横杠为 null，酒店管理的 Special 单独按逐年统计明确的零保留。
- `rows(2011)` 返回学院、学籍等级、人数，非合计格共 870 个，含转院分部和 Special。另用 `entry(year)` 取各单位首次入学及 2011 其他边缘。`progress_rows()` 仅历史 22 秋。文件版本以原报告内容为准，网址上传年月不作统计期。

```powershell
python -B -m university.census.faculty_detail.extension.cornell_standing check
python -B -m university.census.faculty_detail.extension.cornell_standing replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_cornell_standing.py
```

重读需联网和 PyMuPDF。依原目录改用 HTTPS，单份限制 500 kB。
