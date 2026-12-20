# 校方教师统计分项与异源校验

各校均按原始统计对象单独报告。学校报告的任职人数、学院分项或岗位全时当量都不能直接给出为某个本科专业授课的人数、班次或可调度工时。`progress_rows()` 只产生 `real_partial / reference_only` 记录，不填分班 N、K 或通过字段。

在仓库根目录执行。`check` 用标准库核对已发布的汇总数及原表坐标。`replay` 联网重读校方公开文件，只在内存中处理。可把学校域名作为最后一个参数。Rice 重放另需 PyMuPDF，复核环境为 1.28.2。原始文件和个人名单均不随代码发布。

~~~sh
python -B -m university.census.faculty_detail check
python -B -m university.census.faculty_detail replay illinois.edu
python -B -m university.census.faculty_detail replay gatech.edu
python -B -m university.census.faculty_detail replay rice.edu
python -B -m pytest university/census/faculty_detail -q
~~~

## 数据字典

每个学校的 JSON 保留 school_id、统计期、指标说明、来源及 facts。source 或 sources 的 url 定位官方页面或精确查询，accessed_utc 记录查阅日期，observed_sha256 指当次响应字节，selected_sha256 指经确认汇总单元的规范化 JSON。重放遇到源表变动且所选事实未变时单列 changed_raw_same_selected。原值或坐标有变时暂停验收。null 表示原表没有所选值或统计范围未提供，不能直接视为零。列名和数值数组按位置对应。金额与工时未参与。总行、小计与部门行不能叠加。

## Illinois Urbana-Champaign

[校方 DAIR](https://dair.illinois.edu/access-data/employee/)提供归属、支付单位和职类等聚合筛选。[illinois.edu.json](illinois.edu.json)来自 41 份公开 CSV。每个财年按 Rank/Classification 逐项过滤 Faculty，再读取 College/Administrative Unit。不同视图的统计对象分开。

| facts 子表 | 单位和归属 | 汇总复核 |
|---|---|---|
| home_college | EmployeeHeadcount 页，按归属单位，Distinct count of Edw Pers Id，人数 | 每个单位和职级的边际与[前批](../margins.json) 独立的 faculty_by_unit 及 faculty_by_home_department 的 All 行一致 |
| pay_college | EmployeeFTE 页，按支付视图的学院或行政单位，Job Fte 每 0.01 个全时当量记为 1 | 对照不筛职级时的同表学院总值、不筛学院时的各职级及 Faculty 总量 |
| pay_department | 同上，以 Pay Department 精确过滤七个样本部门，每 0.01 FTE 记为 1 | 逐部门对照原始 Employee Group 中 Faculty 值，无全体部门分母，reported 为空 |

columns 前 12 项是职级或分类，末项是 Faculty 合计。reported 是另行取得的该视图合计。rows 是单位 × 分类。sources 中 Headcount-i / FTE-i 对应从 0 起的职级列。dept-i 和 dept-rank-i 按七个 Pay Department 英文名排序对应，网址含完整筛选条件。字段里出现 Postdoc、Clinical Faculty 和 Teaching Faculty 等，不能只取前三个教授职级当全体。单位名称相同也不表示支付和归属逐人对应。

| 财年 | 归属单位数 | 归属人数 | 支付单位数 | Job Fte | Siebel School 支付 FTE |
|---|---:|---:|---:|---:|---:|
| 2024–25 | 23 | 3,914 | 24 | 3,654.27 | 129.63 |
| 2025–26 | 22 | 3,986 | 23 | 3,724.53 | 136.28 |
| 2026–27 | 23 | 3,897 | 24 | 3,642.84 | 142.37 |

每项精确到原表百分之一 FTE，所有行列均核对，单位数仅计原查询返回的非空单位。2026–27 财年仍在进行。七个部门是校方计算、数学、经济、电气与计算机工程、物理、统计、化学单位，保留原始 Pay Department 标签，不能表示全体院系。

## Georgia Tech

[校方披露页](https://irp.gatech.edu/disclosures/faculty-demographics)标注 Fall 2025。按该页 Academic Faculty 的职称范围取前两张表各自末列并核对八个单位，保留人数总计。第三张表为七个学院的 Tenured/Tenure-Track，按 Regents Professor、Professor、Associate Professor、Assistant Professor、总计排列。未单列的职级保留空白。发生网页变化时参考[选定数据](gatech.edu.json)与字段摘要，不从比例倒推人数。

[同年 Fact Book](https://irp.gatech.edu/sites/default/files/FactBook/2025_FactBook_Final.pdf) 的 PDF pp.42–43 已单独整理于[前批表](../gatech.json)。两份资料均能独立核对。披露页 Faculty 1,544 比 Fact Book 1,466 多 78，终身及终身轨 1,012 比 1,003 多 9。校方未在这里提供对账说明。disclosure_minus_factbook 保留每个单位和可比列的差额，省略值不补零。不能把不同来源两行相减解释成同一批人的岗位变动。暂停作为校准依据。

## Rice

[校长办公室年度报告](https://president.rice.edu/sites/g/files/bxs4881/files/2023-12/SOU-2023.PDF)第 21 页以 2023-11-01 HR Census 初步数报告 Instructional Faculty FTE。原定义覆盖纯教学或主要从事教学、研究和公共服务的岗位，排除有终身教职的行政人员和研究教师。表格为栅格图，人工逐项核读标签。重放先校验 PDF 哈希与页眉，再抽取该页 1200 × 590 的图，逐柱按两个颜色分段对比高度。图形校验只能识别较大错位，不能替代标签核读。

[rice.edu.json](rice.edu.json)以 0.1 FTE 为整数单位，列为图例 NTT、TTT 和柱顶合计。七个学院加 Other Divisions 的柱顶共 832.7，与页眉 832 差 0.7，未强制调平。Other Divisions 的 TTT 没有数字标签，仍为空。初步数、原始图形精度和年度均限制使用，不外推至当前秋季或用于真实教学能力。


## MIT

[MIT Facts 2023](https://facts.mit.edu/wp-content/uploads/2024/03/MIT-Facts2023-Accessible-with-Cover-and-Map.pdf) 第 13 页、[2024](https://facts.mit.edu/wp-content/uploads/2025/01/MIT-Facts2024-Accessible-with-Map-and-Cover.pdf) 第 13 页和 [2025](https://facts.mit.edu/wp-content/uploads/2025/11/MIT-Facts-2025-Accessible-with-Map-and-Cover.pdf) 第 15 页均采用前一年 10 月的人数。PDF 页码计入封面。另取各表前一页 Faculty (professors of all ranks) 人数独立核对。最新的 2025 年 10 月数据已归入[前批](../margins.json)。

| 统计月 | school_counts 七行和 | engineering_and_computing_shared 交叉人数 | 扣除交叉后的教授与 reported_professors | instructional_staff 末列 |
|---|---:|---:|---:|---:|
| 2022-10 | 1,216 | 136 | 1,080 | 2,087 |
| 2023-10 | 1,230 | 141 | 1,089 | 2,109 |
| 2024-10 | 1,229 | 139 | 1,090 | 2,103 |

[mit.edu.json](mit.edu.json) 中 school_columns 对应六个学院和 Other。工程与计算学院按校方脚注重叠。staff_columns 前三列为各级教授，分别相加核对上表去重后的教授数。六类相加对照 Instructional Staff 末行，包含荣休、讲师、技术指导、实践教授及兼职等。没有学院 × 职级交叉表，没有本科实际授课记录。

两路读取校方 PDF 表格文本（Exa 与独立网页 PDF 阅览）并分别解析核对。本环境直接下载遇到 HTTP 403，未保存原始文件，observed_sha256 为空。通用 replay 运行至 MIT 时只执行本地验证，返回 replay=false 和独立命令。若手边有这三份原件，可把上述人数行及两张表连同交叉脚注按阅读顺序另存为 UTF-8 纯文本，文件名使用版次 2023.txt、2024.txt、2025.txt。每行标签在前，数值在后，保留逗号和英文标题。使用下列命令重读并逐项核对。

~~~sh
python -B -m university.census.faculty_detail.mit <folder>
~~~


## 加州大学五个地点

[UCOP Employee FTE](https://www.universityofcalifornia.edu/about-uc/information-center/uc-employees-full-time-equivalent-fte) 首页更新时间与嵌入式仪表板统计月分开。仪表板 [Headcount](https://visualizedata.ucop.edu/t/Public/views/EmployeeFTE_0/Headcount) 和 [FTE](https://visualizedata.ucop.edu/t/Public/views/EmployeeFTE_0/FTE) 的表头均为 2026 年 10 月，保留全部 Location type 和全兼职类型。Headcount 将当期有收入者按主要任职计一次。FTE 按各个岗位的努力比例累计，JSON 每 0.1 个 FTE 记 1。地点的统计范围可能含医疗机构等，未单独剥离本科教学组织。临床、驻院与兼职合并在同一列，不能拆分。

| Location | Ladder-rank and Equivalent 人数 | Clinical/In-Residence/Adjunct 人数 | Lecturers 人数 | Faculty 人数 | Faculty FTE |
|---|---:|---:|---:|---:|---:|
| Berkeley | 1,649 | 177 | 931 | 2,757 | 2,164.9 |
| Davis | 1,628 | 1,186 | 396 | 3,210 | 2,623.6 |
| Irvine | 1,482 | 999 | 346 | 2,827 | 2,178.7 |
| Los Angeles | 2,052 | 2,759 | 843 | 5,654 | 4,458.1 |
| San Diego | 1,685 | 1,634 | 365 | 3,684 | 3,006.8 |
| 全系统 | 11,845 | 10,453 | 3,735 | 26,033 | 20,494.7 |

[uc_locations.json](uc_locations.json) 共用一份原表，locations 指明五个研究对象与校方 Location 的对应。保留 Grand Total 及全部 13 个地点作分母校验，其他地点不入进度表。facts.Headcount 和 facts.FTE 各四列。sources 后缀 0、1、2 分别是按前三列标题筛选的 PDF，3 为未过滤 PDF，control 为全系统 CSV。在每张 PDF 第 1 页右下表按表头和位置提取 Faculty 一列。筛选后逐行核对仅剩一列的行合计，并与全系统 CSV 同月职类总数交叉核对。visible_minus_reported 为可见分项和减报告合计，within_location 逐行，across_locations 逐列。整数人头须完全一致。n 个 FTE 分项与独立合计容许的显示舍入界为 (n+1)/2 个 0.1 FTE。本次所有可核项均为零差额，空白保留 null。

重读需 PyMuPDF。运行 `python -B -m university.census.faculty_detail replay berkeley.edu` 即重读整个 UC 表。单次 CLI 运行内五校共用同一份重读结果。仪表板滚动更新至下个统计月时会触发校验停止，不会将新版错记到当前月份。


## Yale

[OIR W054 院系表](https://oir.yale.edu/data-browser/faculty-staff/faculty-staff-headcounts/university-faculty-rank-and-department-w054) 与 [W055 学院表](https://oir.yale.edu/data-browser/faculty-staff/faculty-headcounts/faculty-headcount-school-and-rank-w055) 在 2026 年 11 月更新。各页 Download as CSV 用于逐格提取，Download as PDF 前三页用于独立核对校级合计，末页为统计说明。两份报表共用 Workday 与 OIR 人事快照，交叉检查只能验证提取及报表间一致性。复核命令为 `python -B -m university.census.faculty_detail replay yale.edu`，需要 PyMuPDF。脚本从公开页面动态读取校方访客下载链接，无登录、个人 Cookie 或本地账户依赖。

| 学年 | W054 最细报告单位 | Ladder | Non-Ladder | Visiting | 合计 | 其中医学与公卫公开列明的非雇员 |
|---|---:|---:|---:|---:|---:|---:|
| 2024–25 | 64 | 3,576 | 2,957 | 175 | 6,708 | 943 |
| 2025–26 | 66 | 3,668 | 2,988 | 180 | 6,836 | 994 |
| 2026–27 | 67 | 3,737 | 3,055 | 121 | 6,913 | 994 |

[yale.edu.json](yale.edu.json) 中 facts 的 W054-CSV 有 723 个原始数值，W055-CSV 有 313 个。每行前 3 项为学院、分部、明细，空字符串保留该级未细分状态。后七项按 columns 对应 Ladder 的 Tenured、Term、Continuing，Non-Ladder 和 Visiting 各自的 Instructional、Research。未出现该类组合时保留 null。W054-PDF 依次列三个大类和总计。W055-PDF 在上述七列中每个大类后插入小计，末项为全校合计。reconciliation 给出共同分组和复核结果。W054 将工程各单位合到学院，FAS 跨学科分部拆回三个中心或单位，其中 Yale College 对应 W055 的 Other Yale College。两表按 24 个共同分组逐列核对，另核对两份 PDF 的各项合计。没有把上级小计再叠加到明细。

两表按主要任职所在单位计人头，含全职、兼职、主要任职是教师的行政人员、校方列明的非雇员。完全联合任职只计一处。分子生物物理学与生物化学归入 FAS。2025–26 修订排除无薪休假，此前年度未追溯调整。Ladder 内含部分专业学院的非终身轨岗位。Instructional 包含荣休等，不提供实际授课记录。2026–27 计算机科学七列可见人数和为 54，其中 Non-Ladder Instructional 为 11。经济学相应为 76 和 21。两者都不能转作本科教学容量。


## Boston University

[校方 ASIR Fact Sheet](https://www.bu.edu/asir/bu-facts/fact-sheet/) 的 [2024–25 版](https://www.bu.edu/asir/files/2025/07/G3b-Fact-Sheet-FY2025.pdf)与 [2025–26 版](https://www.bu.edu/asir/files/2026/06/G3b-Fact-Sheet-FY2026.pdf) 分别采用 2024、2025 年 11 月末的薪酬档案。第 1 页学院表给出 Instructional and Research Faculty，排除海外教师。第 2 页 A、B 表分校区提供教职人员与全职教师职级。Medical Campus 另注排除 extramural faculty。雇佣时间比例折算的 FTE 含研究岗位。未提供本科实际教学 FTE。

| 统计月 | 全职 | 兼职 | 合计 | 公布 FTE | 学院 FTE 和减公布值 | 校区 FTE 和减公布值 |
|---|---:|---:|---:|---:|---:|---:|
| 2024-11 | 3,412 | 1,122 | 4,534 | 3,842 | +2 | 0 |
| 2025-11 | 3,434 | 978 | 4,412 | 3,793 | 0 | +1 |

[bu.edu.json](bu.edu.json) 以 by_school_columns 标明 by_school 列次，18 个有值单位另保留 BUA、CELOP、XRG 三个全空单位及 TOTAL。去除单位缩写后的脚注字母。CAS 包含原 GRS，CDS 包含 Bioinformatics，OTHER 含 KHC 等小单位。by_campus 及 full_time_by_rank 均按 campus_columns 列出，后一表的五类职级只对照全职人数。2025 年 11 月 CDS 的全职 24 人、兼职 14 人、合计 38 人、27 FTE。两页教师人数合计与全兼职分项一致，学校标明 FTE 总数受舍入影响，均保留原差额。重读两页按原列位置提取，命令为 `python -B -m university.census.faculty_detail replay bu.edu`，需要 PyMuPDF。


## Stanford

IR&DS [按学院统计](https://irds.stanford.edu/data-findings/professoriate-faculty-school) 和 [按任职类型统计](https://irds.stanford.edu/data-findings/professoriate-faculty-tenure-status) 的两张表均为每年 9 月 1 日主要任职口径，覆盖 2016–17 至 2025–26 学年。Professoriate 包括终身轨、其他非终身轨、大学医疗系列及指定中心部分 Fellow 等。含休假者，排除荣休。全校数不代表本科开课人数。

[stanford.edu.json](stanford.edu.json) 中 facts.school 与 facts.tenure 各按同名 columns 列次，末列均为去重全校人数，逐年与四个任职类型之和核对。Earth 与 Sustainability 分列，前者从 2022–23 起空白，后者此前为空白。土木与环境工程在工程及可持续发展、Bioengineering 在工程及医学两方计入。school_sum_minus_distinct 逐年保留可见单位分项和减全校人数，依次为 20、25、25、23、24、25、59、59、59、58。2025–26 年单位合计 2,460 项，去重为 2,402 人。不能将差额再全数分配到某个交叉部门。没有按学院 × 任职类型的联合分布。

运行 `python -B -m university.census.faculty_detail replay stanford.edu`（需要 PyMuPDF）。直接重读校方两张 Tableau PDF 内的印刷数字表，并核对年度、坐标、表头及合计。
