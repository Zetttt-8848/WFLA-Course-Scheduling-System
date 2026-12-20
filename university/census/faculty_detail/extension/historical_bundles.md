# 独立匿名样本的工程本科首学期共选

[LAK 2014 会议论文](https://doi.org/10.1145/2567574.2567589) 的[存档](https://hdl.handle.net/2027.42/110782)公布一所美国中西部大型大学工程本科首学期的修读组合。方法部分没有披露校名。**这组数据不归属于任何目标学校**，也不计入 41 校完成度。存档机构与作者单位均不能用来确定样本学校。

## 可直接核验的信息

论文给出 2001 秋至 2012 秋两个入学端点，另称组合分析跨十年。只引用文中合并统计，不指定各年观测。样本基数 12,836，按首学期六类起始数学课分出的 Table 4 总基数为 12,071，差 765。每类只公布最高频的五种搭配，共 30 组，频次合计 2,939，覆盖分层基数的 24.35%。未列 9,132 次的具体组合。

| 开始时的数学课 | Table 4 分母 | 已列组合频次 | Table 5 超过 13 学分 | 不超过 13 学分 | 两表分母差 |
|---|---:|---:|---:|---:|---:|
| 预备微积分 | 578 | 211 | 339 | 239 | 0 |
| 微积分 I | 4,418 | 1,260 | 2,963 | 1,455 | 0 |
| 微积分 II | 3,208 | 764 | 2,147 | 1,057 | 4 |
| 应用荣誉微积分 II | 849 | 187 | 601 | 246 | 2 |
| 多变量微积分 | 2,315 | 407 | 1,629 | 669 | 17 |
| 微分方程 | 703 | 110 | 532 | 168 | 3 |
| **合计** | **12,071** | **2,939** | **8,211** | **3,834** | **26** |

Table 5 共 12,045 次，超过 13 学分占 68.17%。两表分母不齐，未补足差额或假定共同个体记录。Table 4 已列组合中有 2,170 次 13 学分、739 次 15 学分、30 次 16 学分。**已列组合的学分分布不能代替全样本。**

## 组合解码

[数据文件](historical_bundles.json) 的 `facts.patterns` 每条给分层数学课、公布频次、整学期学分和组件列表。组件索引使用本地简称，释义见 `codes`，没有真实班号。原表中的讲授和实验勾选分别记录。微分方程组的首行还选多变量微积分，因此保留两个数学组件。

`controls.pair_counts_visible_patterns_only` 对每条已列组合的不同组件生成无序两两组合，并累加该行频次，共 86 对。例如微积分 I 与编程导论的两行是 402 和 232，合计 634。每条组合可进入多个课程对，不能相加当学生人数。未列组合对课程对的贡献未知。数据描述实际修课的历史组合，不包含选课前需求、候选志愿、开课时段或教师可用性。迁移到其他学校、学期或实际课号需要另作假设。

## 检查

```bash
python -B -m university.census.faculty_detail.extension.historical_bundles check
python -B -m university.census.faculty_detail.extension.historical_bundles compare --text tables-4-5.txt
python -B -m unittest university.census.faculty_detail.extension.test_historical_bundles
```

公开[PDF 文字](https://deepblue.lib.umich.edu/bitstream/handle/2027.42/110782/Customized%20Course%20Advising%20Investigating%20Engineering%20Student%20Success%20with%20Incoming%20Profiles%20and%20Patterns%20of%20Concurrent%20Course%20Enrollment.pdf%3Bsequence%3D1)可由网页搜索核对，原链接直连返回 403。记录所选数据摘要，不提供虚构的文件摘要。`compare` 已按公开表格文字运行，输入为带表题和列分隔符 `|` 的两个 UTF-8 表，按原文顺序，保留空格，原表频数中的整数不插入千分位。程序核对全部 30 行的列勾选、频次、总学分和印刷占比以及 12 个负荷人数。成绩与个人属性不入库。

`historical_bundles.records()` 返回带上述范围的汇总，`school_id` 强制为空。不提供面向目标校的进度记录。
