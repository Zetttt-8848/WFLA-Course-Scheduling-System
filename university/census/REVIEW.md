# 校方公开统计的逐表核读

[review.json](review.json) 有 9 校、14 份资料、18 条学校与主题记录。统计年份、URL、查阅日期、原表分项、数值单位及证据类型分别保存。字段 via 中 web 与 exa 表示通过相应检索工具读取公开原表，local 表示直接下载文件。使用原表标识定位，逐一转录公开数字，避免混入个人资料。

[核对程序](review.py) 验证表格算术、给定域名、跨表对应关系、预期差异和转录内容的 SHA-256。只有 3 个原件能由本机自动下载核对，其余 11 个文件没有原件哈希。转录摘要仅用于检查发布数值是否原样保留，复核内容仍需按链接、期别与表名回查原件。校方站点可能已切换年份。

~~~sh
python -B -m university.census.review check
python -B -m university.census.review check-direct
python -B -m unittest university.census.test_review
~~~

第一、三条仅需标准库。第二条另需 PyMuPDF 1.28.2，下载 Boston College、NYU Tandon、UNC System 的资料，核对原图或网页。网页原始哈希变化会提示，并核对页面上带年份和标签的三个数字。PDF 哈希变化时停止。

## 2025 秋的 CDS

[31 校可下载的 CDS 批次](POPULATIONS.md)之外，本批核读另外 5 校 B1，其中 4 校同时核读 I1A。数据未并入前两批文件。FT 与 PT 在学生列仅指本科。B1 表头通常允许校定报告日或 10 月 15 日，本表只确认秋季年份。I1A 为校方按 CDS 定义填报的教学人员，不推定实际负责本科课程。

|学校和原表|本科 FT|本科 PT|本科合计|研究生含专业学位|学生合计|教学 FT|教学 PT|教学合计|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|[Brown，B1 页 1](https://tableau.brown.edu/t/PublicContent/views/CommonDataSet/B-Enrollment.pdf?%3AshowVizHome=no)|7,179|772|7,951|3,988|11,939|未核|未核|未核|
|[Johns Hopkins，pp.4、33](https://oira.jhu.edu/wp-content/uploads/2025-2026-CDS-Johns-Hopkins-University-v2.pdf)|5,679|675|6,354|23,615|29,969|1,572|117|1,689|
|[MIT，B1、I1A](https://ir.mit.edu/projects/2025-26-common-data-set/)|4,525|36|4,561|7,255|11,816|1,362|324|1,686|
|[NYU，B1、I1A](https://www.nyu.edu/content/dam/nyu/institutionalResearch/documents/cds-2025-2026/CDS%202025-2026%20FINAL%28including%20G%20July_2026%29.pdf)|28,283|1,188|29,471|27,804|57,275|3,086|3,521|6,607|
|[UNC Chapel Hill，B1、I1A](https://oira.unc.edu/wp-content/uploads/sites/297/2026/06/CDS_UNCCH_2025-26_20260615.pdf)|21,016|991|22,007|12,092|34,099|2,118|546|2,664|

B1 的 FT 与 PT 各自合并原表分项。Brown 包含 7,196 名攻读学位学生及另 755 名非学位学生。MIT 的三个层次合计同[注册处主表](mit_enrollment.json)相符。NYU 另有[工程学院](https://engineering.nyu.edu/about/fast-facts)在读 7,056 人，本科 2,888、研究生 4,168。学院数与校级数字保持分开。

## 其他统计与交叉核对

- [UNC 校方 Table 4](https://oira.unc.edu/wp-content/uploads/sites/297/2025/11/Table-4-Fall-2025.pdf) 取 2025 秋 11 个有本科数值的 School Total，按本州居民与非居民分别读取 HC 和 FTE。各列加总与原表吻合。本科 HC 为 22,007，FTE 为 21,443。Medicine 的 Allied Health 不另计。[UNC System 初值](https://www.northcarolina.edu/wp-content/uploads/unc-system-images/news/sept-2025_enrollment.pdf) 取 UNC-CH 行，2025 秋总人数与 CDS 相同。
- [Chicago 学生](https://data.uchicago.edu/data-students/)按 2025 秋本科、研究生、非学位及其他三行核对总数 19,140。[人员](https://data.uchicago.edu/data-employees/)总数 3,740 包含 BSD 临床和其他学术职位。不得当作本科任课人数。
- [Virginia 招生办](https://admission.virginia.edu/admission/statistics)只用 2025 秋 On Grounds 表内的三个数字，未合并其他地点。
- [Harvard 学生](https://oira.harvard.edu/factbook/fact-book-enrollment/)取 2026 年 10 月 15 日 College 的 A.B./S.B. 6,563 人和 Extension 的本科统计 498 人。Extension 另有 ALB 一行 363 人，不与前一项叠加。跨院登记可能重复，校级 24,067 为单独公布的学位学生总人数，含研究生。[Harvard 员工](https://oira.harvard.edu/factbook/fact-book-faculty-staff/)取 2026 年 10 月 31 日 Faculty 列、11 个学院的已公布数字。带薪人员按主岗共 2,224 人，带薪任命 FTE 为 2,053.2，按不同单位分别加总核对。
- [Boston College，2026 秋](https://sites.bc.edu/dataportal/wp-content/uploads/sites/268/2026/11/2026-Enrollment-Flier.pdf)按图中颜色、位置和标签核对六个本科学院分项。日间学士四院合计 9,724，再计 Woods 和 Messina 得 10,365，与全体 15,451 减校级研究生 5,086 相符。图中八个研究生分项之和为 5,129，比同图研究生总数多 43。未判定重叠或其他原因，保留原值，暂不据此分配资源。原图十项 Top Majors 按原顺序列出，没有关于双专业去重的证据，不能作全部专业清单。
