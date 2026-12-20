# 学年、财年与秋季报告的区别

[四校补充表](periods.json)保留原有时段及对象。学年 AY、财年 FY、秋季 fall 不能互换。数据按原表列名和页码或分表名定位。每一行使用公开的汇总数字。此批新增四校的人员数字后，名单中每校均有校方学生与人员统计旁证，但可能不同期、范围不同，也无法确定各专业实际可用的教师人数。

|校方来源|学生期别|人员期别|口径和差异|
|---|---|---|---|
|[Boston College 2025–26 Facts at a Glance](https://www.bc.edu/content/dam/bc1/offices/irp/ir/factbook/at_a_glance/2025-2026%20Facts%20At%20a%20Glance.pdf)|2025 秋，p.2|AY2026，p.1|9 个学院的全职教师按 4 个职级合计 932。人员统计时点未套用相邻员工表的日期|
|[Brown 年度财务报告](https://www.brown.edu/sites/default/files/financialreports/Presidents_Financial_Report_FY26.pdf)|FY2026，PDF p.2|FY2026，PDF p.2|财年截至 2026 年 6 月 30 日。校园教师 889 含各级教授、讲师及高级讲师。医学教师 592 单列|
|[UC Irvine Facts and Figures](https://uci.edu/about/facts-and-figures.php)|2025–26，Enrollment|2025 秋，Workforce|原表列出 ladder-rank 1,536，其他教学人员 1,527。包括学生雇员的人员总数不能当作师资|
|[Virginia CDS 2024–25](https://api.sites.provost.virginia.edu/assets/285/CDS_2024-2025_508.pdf)|2024 秋，p.3|2024 秋，p.34|B1 按本科 FT、PT 分别合并原表四个分项。I1A 教学人员全职 1,662、兼职 60。保留原年，不填入 2025–26 的缺项|

- Boston College 的 2025 秋研究生及专业学位项目中，各学院表可重复计入同一人，汇总按人去重。校方明确说明该规则，分项相加 5,198，去重合计 5,153。全日制和非全日制各差 42、3。45 是登记差额，未必恰有 45 名重复学生。同页日间学士人数 9,677 含 449 位在海外的交换生。此证据提示 [2026 秋校图](REVIEW.md) 的 43 人差额也需查重，但不能直接用上一年度规则判定本期原因。
- Brown 的财年在读本科、研究生含医学两项与 2025 秋 CDS 相符。原表未就人员数字另行指定学期，故不将其重标为 2025 秋。
- Irvine 校方表本科为 29,145，[UC 年报](CROSS_SCHOOL.md) 2025 秋为 30,260，相差 −1,115。研究生两类合计与年报相差 −335，总人数相差 −1,450。统计期不同，不强制调平。
- Virginia 的 2024 秋 CDS 本科、研究生和总人数分别比 IPEDS 多 16、45、61。无法从这三项差额判断具体学生类别或校区归属。

标准库命令检查转录完整性、职级加总、全校及跨表差额。第二条命令需 PyMuPDF 1.28.2 并重新下载 Brown 和 Virginia 原件，核对哈希与原表。Boston College 及 Irvine 通过网页工具核读校方表，原件未锁定，仍需人工核查。文件哈希与录入内容摘要各自独立。

~~~sh
python -B -m university.census.periods check
python -B -m university.census.periods check-direct
python -B -m unittest university.census.test_periods
~~~
