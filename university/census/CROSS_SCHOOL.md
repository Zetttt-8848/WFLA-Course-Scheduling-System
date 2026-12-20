# 跨校同表复算与校区口径差异

[2025–26 Common Data Set 提取结果](cds.json)覆盖名单中 26 校。另有 [UC 五校区两年](uc.json)同口径记录。两组都独立于 [NCES 秋季 2024 版](README.md)，不拼成单一学期，不用它们填补院系授课人数或选课需求。

## 复算

在仓库根目录用标准库核对记录与跨表差异。

~~~sh
python -m university.census.cds verify
python -m university.census.uc verify
python -m unittest university.census.test_cross_school
~~~

如需从原表重取，在独立 Python 环境运行下列命令。程序只下载固定的公开文件，缓存于 tmp/census 下，不在仓库发布源表。两条命令分别在空缓存上验证过。原始材料换版后请保留旧版记录，不能直接用新资料覆盖旧日期。

~~~sh
python -m pip install PyMuPDF==1.28.2 openpyxl==3.1.5
python -m university.census.cds replay
python -m university.census.uc replay
~~~

CDS 快照来自各校公开的 24 份 PDF、3 份工作簿，合计约 26.3 MB。CMU 的 B 与 I 为不同文件。工作簿仅只读解析保存值，不运行公式，不打开外链。部分校方使用 Google 或 Box 发布文件，官网入口和资源地址均保留。Google 表格导出会改变压缩包，因此另锁定所有参与计算的标签、日期与单元格的哈希。工作簿原包发生变化但数据与标签完全相同会明确报告。其他原包变动会停止复算。

## CDS 字段

[cds_sources.json](cds_sources.json) 以 school_id 对应每一行统计，给出学校发布入口、文件 URL、原始哈希、提取日、B1 和 I1 的统计时间、PDF 页号、版式及范围。采用各校填报表内的人数。B1 在读与 I1 教学人员分别对应自己的报告时点；表头使用校定日期或 10 月 15 日选项时，不将某一个日期当成已确认的校方统计日。缺少可直接核实日期的记录保留版本标识。

| 字段 | 原表与换算 |
| --- | --- |
| undergraduates_full_time、undergraduates_part_time | B1 中 Total Undergraduate 下 FT 与 PT 的公布分项分别求和。若另有合计列，先核明细之和。两种并排版式各自读取 3 或 4 个分项。未保存性别分项 |
| undergraduates、graduates、students_total | B1 的本科合计、研究生合计、全体合计。再次核对 FT + PT 等于本科、本科 + 研究生等于全体 |
| instructional_full_time、instructional_part_time、instructional_total | I1 的 A 行教学人员 FT、PT、合计，核对分项之和。依各表 CDS 定义，不能当作本科实际任课人数、FTE 或可用工时 |
| 三份 xlsx | CDS-B 的 C18:E18、C26:E26 及 C51、C52、C53，CDS-I 的 I21:K21。工作簿中的其他答题或计算区域不取数 |

26 校的三项关系均能核对。Columbia College/Engineering 和 General Studies 版的 B1 范围重叠，只用前者，校方脚注明确包含部分 General Studies 学生。CMU 的 B1 包含 Pittsburgh 和 Doha 条目。Princeton 的全部本科 5,916 中含非全日制 91，不能仅以全日制 5,825 代表。Georgia Tech 的本科、研究生、全校数字分别等于 2025 年校方 Fact Book 的相应数字，教师人数仍保留来源口径。CDS 的缺校由 crosswalk.json 与 cds_sources.json 的域名差集确定。只见网页目录、仪表板、无法下载的报告或另一个年度的文件都未记入本批数字。

## UC 系统级表

[uc_sources.json](uc_sources.json) 给出两个年度的 UC Annual Financial Report 和 2026 Accountability Report 第 2 章工作簿链接及哈希。取 Campus Facts in Brief（未经审计）三行 fall enrollment，2024–25 报告 PDF 第 8、9 页及 2025–26 报告第 6、7 页。保留本科、研究生、总人数，不把 University Extension 注册人次计入，不用员工与教师合计 FTE 代替教学人员。

报告年度跨两个自然年。将报告中的各校区本科人数与工作簿 2.1.4 的 A19:E20 按秋季年份核对，九校区本科合计分别为 2024 秋 236,070 与 2025 秋 237,616。本科行跳过 San Francisco 的空单元，研究生行则保留原位置。输出仅含目标五校区。工作簿 H3:K13 的校园居住细分列**明列 2024**，按加州居民、美国境内非居民、国际非居民拆分，并按类别核对九校区之和。2025 年未将上期细分代入。

[差异明细](uc_differences.json) 为 UC 数值减去对应来源。2024 秋对照 IPEDS 的五校区本科数全部相等，四个校区的研究生数不一致。2025 秋对照本批 CDS，Davis、San Diego 本科相同，Berkeley 相差 −391、Los Angeles 相差 +1，Irvine 没有本批 CDS 对照。两表的总体、统计日和项目边界均需核实，目前未证明差异成因。保留差异，不强制调平。
