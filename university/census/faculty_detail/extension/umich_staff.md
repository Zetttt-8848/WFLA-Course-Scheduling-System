# Michigan Ann Arbor 2026 年 11 月人员统计

[校方 OBP](https://obp.umich.edu/campus-statistics/faculty-staff/) 11 月 30 日发布的[职级明细](https://obp.umich.edu/wp-content/uploads/pubdata/factsfigures/facstaffdetail_umaa_Nov2026.pdf)及[人员汇总](https://obp.umich.edu/wp-content/uploads/pubdata/factsfigures/facstaffsumm_umaa_Nov2026.pdf)，统计时点为 11 月 1 日。仅保留 Ann Arbor Campus 的 Faculty 数，包含医学院，不合并 Hospital Staff。主要岗位只计一次。Regular Instructional 与 Regular Clinical Instructional 包含有薪和无薪任职，其他岗位按带薪聘任统计。

| 2026 年 11 月 1 日 | 人数 |
|---|---:|
| Tenured / Tenure-Track | 3,176 |
| Regular Instructional Not on Tenure-Track | 75 |
| Lecturer，不含 Adjunct | 1,256 |
| Regular Clinical Instructional | 2,778 |
| 以上 Regular Instructional 合计 | 7,285 |
| Regular Faculty 合计，含研究及馆员等 | 8,160 |
| Faculty 合计，含补充岗位及荣休 | 8,501 |

[JSON](umich_staff.json) 按 years 为各行列次。facts.detail 用 detail_pages_in_order 顺序对应明细第 1–16 页的 Total 行。facts.summary 用 difference_columns 对应汇总第 1 页的 Ann Arbor Campus (Excluding Hospital) 分类，第 2 页注明口径。本批仅新增 2026 期进度。十年数据用于复核，2022–25 年原有出版版次另见[先前抽取](../../campus_reports.json)。

两表内部各年合计均一致。明细第 10 页自 2022 年起分出图书馆员等类别，第 11 页此前无独立数字，保留 null。按可见项合计后与汇总研究及馆员等对照，明细减汇总在 2017–22 年依次为 −1、+16、−9、−44、+14、−4，原表 Faculty 总量也有同额偏差，未调整。2023–26 年均无差额。差异见 detail_minus_summary。这些任职人头不能指示特定学期的本科授课人数或教师工时。

~~~sh
python -B -m university.census.faculty_detail.extension.umich_staff check
python -B -m university.census.faculty_detail.extension.umich_staff replay
python -B -m pytest university/census/faculty_detail/extension/test_umich_staff.py -q
~~~

联网重读需 PyMuPDF。
