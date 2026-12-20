# 校方人数长表与 CDS 第二批

在仓库根目录运行。默认生成本地可筛选工作簿 output/research/populations.xlsx，可用 --output 指定其他位置。工作簿使用本仓库的导出程序及 openpyxl，读取已核查的 JSON，不需下载学校报告。

~~~sh
python -B -m university.census.populations
python -B -m unittest university.census.test_populations
python -B -m university.census.cds_extension verify
~~~

工作簿保留六张表。长表每行表示一处统计坐标，包含域名、秋季年份、校方时点或日期依据、表、学院或行标签、指标、值、单位、空值状态、来源位置、查阅日及链接。原件索引按链接对应到来源清单和 SHA-256。统计校方人数和任命，未转化为有需求的学生、专业授课人数或可用工时。逐校状态的数值格与空白格仅指已展开的表格，无法获得整份资料时格数不填，避免把未查到的报告当作观察到零人。

当前展开 [MIT 和 Georgia Tech](README.md)、[CDS 与 UC](CROSS_SCHOOL.md)、[校内分项](DETAIL.md)、[跨年和任命表](CAMPUS_REPORTS.md)、本批五校、[校方表格补充核读](REVIEW.md)及[四校不同统计期](PERIODS.md)。共 41 校、72 个来源的 3,593 个坐标，其中 2,923 格有数值，670 格原表为空或未列。分项、合计和交叉核对可能呈现同一群体，勿对整个数值列求和。41 校均有学生与人员统计，期别未必一致。数字年份表示秋季，AY 表示学年，FY 表示财年。覆盖范围可能限于单一学院、校区或项目。完整专业与年级覆盖仍未知。跨校比较另有 [IPEDS 报告单位数据](institutions.json)。

## CDS 新增材料

[新增结果](cds_extension.json)与[来源清单](cds_extension_sources.json)不覆盖原有 26 校，合并后为 31 校。[直连缺口](cds_gaps.json)逐项保留其余学校的查阅地址、当次读取状态与复核步骤。在该批基础上，又核读了 5 校 B1 及其中 4 校的 I1A。工作簿标注原件未锁定的核读项，见[补充说明](REVIEW.md)。

|2025–26 校方入口|B1 本科|B1 研究生|I1A 教学人员|取数位置|
|---|---:|---:|---:|---|
|[Georgetown](https://oads.georgetown.edu/commondataset/)|7,908|11,997|1,991|PDF pp.3–4、30|
|[Notre Dame](https://iris.nd.edu/institutional-research/common-data-set-cds/)|8,950|4,254|1,529|PDF pp.3、24|
|[University of Pennsylvania](https://ira.upenn.edu/penn-numbers/common-data-set)|9,989|14,194|1,921|PDF pp.5、26，B1 限传统学位项目|
|[UT Austin](https://reports.utexas.edu/common-data-set/pdf)|44,314|10,686|3,410|PDF pp.5、39|
|[UW–Madison](https://data.wisc.edu/common-data-set-and-rankings/)|39,193|12,629|3,266|CDS-B C18:E18、C26:E26、C51:C53，CDS-I I21:K21|

Penn 的 B1 脚注明列统计范围，只包含传统项目的学位生。B2 的学位生也是 9,989，但本科合计 11,236，相差 1,247。故 B1 的 9,955 位全日制和 34 位非全日制均限相应项目，不能与 B2 本科合计混用。各校 B1 表头给出校定日或 2025 年 10 月 15 日两种可能，I1 按 2025 秋填报，不将两表视作同一天的采集。

在已安装 PyMuPDF 1.28.2 与 openpyxl 3.1.5 的独立环境中复算。程序从学校公布的 Box 或 Google Drive 共享文件下载，只缓存于本地。源文件、年度或关键标签变化会中止本轮。重算保留全日制、非全日制，复核本科、学生总计及教学人员的三项加总。使用 UPenn 的第二张表另核对学位项目人数。原始 PDF 和电子表格不入库。

~~~sh
python -B -m university.census.cds_extension replay --cache tmp/census/cds_extension
~~~

统一进度表由 populations.progress_rows() 补充本批、campus_reports、review 及 periods 的 40 条记录，仅表示 real_partial 统计旁证。其他既有批次继续由 university.inventory 生成。
