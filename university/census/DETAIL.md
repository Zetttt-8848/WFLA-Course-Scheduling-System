# 2025 年秋季的校内统计细表

[detail.json](detail.json) 从 6 校 7 份校方 PDF 抽取 20 张数字表、173 个分项行。页面编号从 PDF 第一页算起。每条记录的 school_id、subject 对应 [discovery.json](discovery.json) 内一个入口，保留 URL、查阅日、文件 SHA-256、学期、日期依据和页码。每张表内的 rows 和 total 数组都按 columns 顺序排列，最后一格为行人数。total 是对照行，不再计入分项。数据为校方人头统计。院校内部有些表是同一群体的不同切法，不能跨表相加。

## 本科学生

下表以本地统计减 [CDS 2025–26 B1](CROSS_SCHOOL.md) 的本科总人数。两种统计可能采用不同日期、学生资格或学校范围。差额只提示复核，不能由差额推断某一学生群体被排除。

|校方来源及范围|校方人数|CDS 本科|差额|
|---|---:|---:|---:|
|[Columbia，10 月 14 日，p.1](https://opir.columbia.edu/sites/opir.columbia.edu/files/content/Statistical%20Abstract/opir_enrollment_degree_level.pdf) 三个本科学院全部项目|9,833|9,285|+548|
|[Princeton，10 月 15 日，pp.1–2](https://registrar.princeton.edu/sites/g/files/toruqf136/files/documents/Registrar_Opening%20Enrollment%20OCT%202025.pdf) 本科项目 A.B. 和 B.S.E.|5,825|5,916|−91|
|[Vanderbilt，9 月 17 日报告，pp.1、3](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/299/2026/09/08064011/2025_Fall_Enrollment_Report.pdf) 本科总计|7,366|7,366|0|
|[Wake Forest，9 月 30 日报告，p.1](https://prod.wp.cdn.aws.wfu.edu/sites/120/2025/10/Enrollment-Report-Web-Fall-2025-2.pdf) 本科总计|5,595|5,595|0|
|[Washington University in St. Louis，第 10 周，pp.1、6](https://registrar.washu.edu/app/uploads/2025/11/Fall-2025-10th-week-enrollment.pdf) 本科层次全部项目|8,164|8,153|+11|

- Columbia 分列 Columbia College、Engineering 和 General Studies。学士项目 9,489 人，另有 213 名证书学生和 131 名非学位学生。此处按学院筛选，不能把 9,833 人当作全部学士项目学生。
- Princeton 的 p.2 分项目、年级，p.10 分项目、专业。p.10 仅含三、四年级，并明确排除访学及非学位学生。按 2025–26 这一列，A.B. 三、四年级 2,077 人与专业表 2,069 人差 8 人，B.S.E. 856 人与 847 人差 9 人。表中保留两条 Computer Science 分项及原表截短的专业名，不能由合并的三、四年级人数推回单一年级。p.2 合计与 CDS 全日制本科恰好相等，未据此判定人群相同。
- Vanderbilt 的 pp.12、13、14、22 分列四个学院的五个年级类别。一年级分为两组，分别为暑期或秋季入学的新生，以及学籍仍属一年级的转入生或已在读学生。Engineering、Peabody 的研究生行不纳入。四院本科年级行合计 7,277 人，p.1 另列交换或海外项目 78 人、临时学生 5 人和 DUS 6 人。合计与 p.3 去重表的本科人数一致。不得把 p.1 的全校重复计数套用到本科生上。
- Wake Forest 按学籍年级和全日制状态统计，保留未分类学生。按原表脚注，包含 WFU 海外项目 243 人及非 WFU 海外项目 534 人，因此校内座位需求不能直接取总数。
- Washington University 按学校类型与学院分组，同一 Arts & Sciences 的传统类别和其他类别分开。另列副学士、学士、证书和非学位四类，核对两表全日制 7,464 人、非全日制 700 人。该校和 Wake Forest 均舍去原表的 FTE 列。

## 教师

- [Columbia，pp.1–6](https://opir.columbia.edu/sites/opir.columbia.edu/files/content/Statistical%20Abstract/opir_faculty_rank.pdf) 统计 2025 秋全职教师。p.5 为含医疗中心在内的 17 个单位，共 4,881 人。前四页分别为终身教职 1,244、Tenure of title 19、终身轨 549、Nontenured 3,069 人。p.2 只有医疗中心四个单位明细，Morningside 小计明示为零，未给其他单位补零。p.6 指出 Tenure of title 无校方薪酬保障，不能并作普通终身教职。助理教授与 Instructor 同列，无法拆分。按单位、职级复核前四页之和与 p.5。
- [Northwestern，Data Book 8.02，p.1](https://www.northwestern.edu/provost/about/ir/data-book/v58/t8.02-full-time-and-tenure-line-faculty-by-rank-and-school.pdf) 原表分 Tenure-line 和 Instructional/Clinical/Research 两栏，分别为 1,469 和 2,925 人。保留 10 个单位列及两组各自的职级行。按职级、学院分别核对可见数字之和，原表空格保留 null，明列的 0 保留为数值。两个面板分别报告，不推算去重总数。

人员统计涉及研究、临床等职能。它们无法给出某门本科课的可用教师、排课负荷或实际授课时间。

## 复核

在仓库根目录运行。第一条只需标准库。后两条在已安装 PyMuPDF 1.28.2 的环境中运行，首次获取官方文件并只在本地缓存。原件哈希不符会停止，更新校方版本前需重新核查年度、表头、坐标和对象。

~~~sh
python -B -m university.census.detail check
python -B -m university.census.detail replay --cache tmp/census/detail
python -B -m university.census.detail export --cache tmp/census/detail
~~~

check 核对来源、页码、行列合计及跨表差额。replay 另从原件重建每一格并与发布数据比较。export 重新生成 JSON，原始 PDF 不入库。
