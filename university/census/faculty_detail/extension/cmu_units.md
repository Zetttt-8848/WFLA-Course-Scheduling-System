# Carnegie Mellon · 2024 秋学院、地点与首次入学

[CMU 官方档案列表](https://www.cmu.edu/ira/university-information/factbook/previousfactbooks.html)中的 [2024 Information at a Glance](https://www.cmu.edu/ira/university-information/factbook/2024-info-at-a-glance1.pdf)，统计日 2024-09-16。仅为当期历史边际，不能把本表接到 2026 生源上。同一批人有多种分法，调用 rows(view) 时需显式选择一种。全校第一层数据仅作校验。

| view | PDF 页序 | 内容 |
| --- | --- | --- |
| units | 3–12 | 原表十个单位，取每页左侧 Fall 2024 的 Total 行。仅八个单位列出 Undergrad，合计 7,744。未列本科返回 null。 |
| locations | 2 | 按认证地点分类，本科 7,289 在 Pittsburgh，440 在 Doha，15 在 Washington Semester。其余 17 地点本科列为 0。 |
| first_time_first_year_full_time | 14、17 | 仅全时首次一年级入学。Pittsburgh 七组 1,807 人，另以第 15 页的纵向小计复核。Qatar 四组 118 人。保存原列代码，不将 CMU 一列视为全校，也未推定代码与单位的对应规则。 |

各地点的 Total、Undergrad、Master's、PhD、Other 五列总数皆对平第 1 页，分别 16,676、7,744、6,408、2,271、253。第 3–12 页对应学院及其他单位的已报项求和，前三个学位层对平，Other 仅 173，相差 80，也使 Total 少 80。第 12 页左右两组均标 Fall 2024，仅保留左组 299，不推断右组年份。对此处歧义不涉及的本科表也独立验算。地点 Doha 的本科 440 与单位 CMU - Qatar 的 452 分属两个口径，差额 12 不作地理流动解释。单位与地点的学生交集、首次以后各年级、转学、未定主修及真实选课请求未知。各列是 Enrollment 的对应学位层，不能混用其他来源的本科定义。

`python -m university.census.faculty_detail.extension.cmu_units check` 离线复核。将参数改为 `replay`，用 PyMuPDF 联网重新读取。JSON 自带表页、来源 URL、读取日期及摘要，未归档原文件和个人信息。测试见 test_cmu_units.py。
