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
