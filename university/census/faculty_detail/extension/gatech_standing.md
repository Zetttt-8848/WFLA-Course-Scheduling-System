# Georgia Tech 学籍等级与新入学路线

[USG 学期注册报告](https://www.usg.edu/research/enrollment-reports/)中的 Georgia Institute of Technology 行给出期中 Academic Data Collection 口径人数。取 2024、2025、2026 秋三期报告的 PDF 第 4、5、7 页，对应表 2、3、5。2024、2025 使用 2025 年 12 月更新版。按 [2026 年 6 月定义](https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/SER_Definitions_062026.pdf)，学生等级 10、20、30、40 对应下表四级，11 为中学与大学双重注册，另列。报告的 Lower Level 含 10、11、20，Upper Level 含 30、40。研究生、专业学位、住院人员总数在 GT 另与各子类核对。

| 秋季 | Freshman | Sophomore | Junior | Senior | 四级和 | 双重注册 | Transients and Other | 研究生等 | 全部 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 | 3,724 | 2,914 | 4,756 | 7,390 | 18,784 | 1,576 | 231 | 32,772 | 53,363 |
| 2025 | 3,818 | 2,708 | 4,871 | 7,666 | 19,063 | 1,706 | 259 | 35,687 | 56,715 |
| 2026 | 3,823 | 2,437 | 4,991 | 8,112 | 19,363 | 1,641 | 316 | 36,944 | 58,264 |

新生表有独立分母。2026 秋新入学共 15,822，含各类学生。其中 3,511 个 Beginning Freshman 可落在四个学籍等级的任一等级。新转入学生的四个等级分别为 19、374、320、59，合计 772。双重注册新生 1,639。不得把 3,511 与 3,823 相减作为留级或转学生人数。全部在册学生中另有 Transient 309、All Others 7，均保留在本级别外。表 3 的 Non-Degree Seeking 150 是研究生等群体的子项。

## 独立核对与差异

- [GT Fact Book 历史表](../../gatech.json)第 11 页按注册处认定的已获学分划分等级。2024、2025 秋 USG 与校方的全校人数分别相同，按四级相减（USG 减校方）则分别为 +1,514、−1,379、−134、−3 以及 +1,836、−1,639、−194、−3。两年四级和的差为 −2、0。2024 秋扣除研究生等的 USG 余额低于校方本科 1 人。各口径独立留存。
- [校方 IRP 2026 秋 Census](https://irp.gatech.edu/disclosures/student-demographics) 的本科 21,320、研究生 36,952。USG 四级和加双重注册、Transient、All Others 为 21,320，数值与本科一致，但没有一一对应证明。USG 研究生等 36,944 比 IRP 少 8，全校也少 8。原因未核实。快照时点和分类规则可能不同，不能校正到任一口径。
- 学籍等级、入学路线、课程级别各自独立。未提供按专业和等级联合分布，不用比例填配。两组分类差异使同一仿真中混用校方本科分母、USG 各等级人头存在风险。

[standings(term)](gatech_standing.py) 默认 Fall 2026。four_standings、others 为不重叠分组，new_students 单独保留。checks 报告 USG 与校方的有符号差。[JSON](gatech_standing.json) 给出原表题、列序、页码、URL 和访问日期，数据为人数。只提取校方两项总计，不收录学生个人信息或人口特征表。progress_rows() 只输出三期真实局部校验信息。

~~~sh
python -B -m university.census.faculty_detail.extension.gatech_standing check
python -B -m university.census.faculty_detail.extension.gatech_standing replay
python -B -m pytest university/census/faculty_detail/extension/test_gatech_standing.py -q
~~~

在线重读依次读取 USG 四份 PDF 和 IRP 一页，最大单份约 10 MB，需 PyMuPDF 和 BeautifulSoup。历史 GT Fact Book 依赖本仓库原始核验表，重放方式见[校方统计说明](../../README.md)。
