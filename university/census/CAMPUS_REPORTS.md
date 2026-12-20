# 三种教师统计及一份跨年注册表

[campus_reports.json](campus_reports.json) 按学校保留原表层次。每一项记录校方链接、查阅日、文件 SHA-256、适用期和 PDF 页码，借助 [discovery.json](discovery.json) 定位原件。人数和任命数取自原表，未按任课时数换算。空白保留 null，核算时只累加原表可见的数值。下列各组口径不同，不排名，也不按学生人数推算教师需求。

## Tufts

[校方 Fact Book，2024 年 11 月 1 日](https://provost.tufts.edu/institutionalresearch/wp-content/uploads/sites/5/Fact-Book-Faculty-by-Rank-and-Tenure.pdf) 在 pp.1–2、5、7、9、11、13、15 分列 8 个学院或学部。其中 5 个给出 62 行下级单位明细，另 3 个仅列学院小计。每行依次保存教授 T、NTT，副教授 T、TT、NTT，助理教授 TT、NTT，Instructor/Lecturer/Professor of Practice 的 NTT 合并列及总数。T 为已获终身教职，TT 为终身轨，NTT 为非终身轨。

- 原表范围包括有相应任命的行政人员和符合条件的全职非终身轨人员。原表排除兼职非终身轨及 adjunct、clinical、research、emeritus、teaching、visiting 等类别。兽医学院另有连续聘任规则，牙医学院剔除无薪职员，医学院包含一名符合校方定义的无薪教授。
- 文理 471、工程 110。按原注，3 位终身教授同时在两边计入，校方去重后的合计为 578。单个院系看到的任命数可含跨院合聘，例如 Computer Science 25 和 Economics 29。各系之和不能直接拿来表示可独立调度的教师人数。
- 使用 pp.17–18 的校级去重数核对 8 个职级与聘任类别。终身教职 395、终身轨 115、非终身轨 461，合计 971。

## Michigan 和 Duke

[University of Michigan, Ann Arbor，2025 年 11 月版，pp.1–16](https://obp.umich.edu/wp-content/uploads/pubdata/factsfigures/facstaffdetail_umaa_Nov2025.pdf) 每页取总人数行的最后四年，数组按 2022、2023、2024、2025 排列。时点均为当年 11 月 1 日。按 PDF 页序输出 16 行，JSON 中 by_pdf_page 的第一项是第 1 页，依此类推。按年核对 4 层小计。2022 年起研究岗位和图书馆等岗位在不同表页列示，所以不接入更早的列。

2025 年 pp.1–5 的四级终身及终身轨人数共 3,229。p.9 常规教学岗位合计 7,293，含 p.8 单列的 2,743 个常规临床教学岗位。校方部分页脚泛称排除 clinical，故保留 p.8 标题和 p.9 实际加总关系，不把该页脚泛化到所有统计。p.16 的 8,526 是包含研究、图书馆、补充岗位和荣休等类别的广义总数。

[Duke Factbook，2025 年 11 月 1 日，p.5](https://ir.provost.duke.edu/sites/default/files/Duke-2025-26-Factbook-FINAL.pdf) 按顺序保存教授、副教授、助理教授、Instructor/Lecturer 及合计。终身及终身轨 1,644、常规教学与研究 433、常规临床 1,952，合计 4,029。非常规另有 398。原表不计 Duke University Health System 雇员。终身及终身轨没有单列 Instructor/Lecturer，不补为零。

## Northwestern

[Data Book T3.01，pp.1、3](https://www.northwestern.edu/provost/about/ir/data-book/v59/t3.01-total_enrollment.pdf) 列出秋季开学注册人数。p.1 分 Evanston 的六个学院及另列的 School of Professional Studies，数组依次为全日制、非全日制。取 p.3 的本科人数核对，未取相邻的 FTE 行。

|秋季|Evanston 全日制|Evanston 非全日制|专业进修学院全日制|专业进修学院非全日制|校表合计|校表减同年参照|
|---|---:|---:|---:|---:|---:|---|
|2024|8,887|107|74|213|9,281|−118，对照 IPEDS|
|2025|8,889|108|85|236|9,318|+279，对照 CDS B1|
|2026|8,993|91|71|279|9,434|暂无对照|

原表截至 2026 年 10 月 30 日，排除 Specials 和 Auditors，在春季 IPEDS 提交前可能修订。差额保留待核，未归因于单一项目或人群。2026 年的注册数字不能与 [2025 秋职级表](DETAIL.md) 直接配对成师生比。

## 复核

第一条只读本地 JSON。第二条在 PyMuPDF 1.28.2 环境中从校方文件重建各表并逐项比对。第三条生成 JSON。后两条使用相同缓存，哈希发生变化时停止。原始文件不入库。

~~~sh
python -B -m university.census.campus_reports check
python -B -m university.census.campus_reports replay --cache tmp/census/reports
python -B -m university.census.campus_reports export --cache tmp/census/reports
~~~
