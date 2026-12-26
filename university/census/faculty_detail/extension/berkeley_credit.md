# Berkeley 课程开设和教学归属两种口径

[规划与分析办公室 CSIR 计量规则](https://opa.berkeley.edu/node/333) 提供了 **2017 秋** 的实际案例。按[教务委员会课程编号规则](https://academic-senate.berkeley.edu/course-toolbox/6.4.1)，1–199 为本科级课程。样本中唯一的 292-007 单独列为研究生级，2 人次、2 学生学分时（SCH）。课程等级无法确定选课学生的学籍。该样本没有披露学生所属学院、真实共同选课关系、课程容量、人员身份、个人课表或可授课时间。

## 可核算范围

| 2017 秋本科级样本 | 教学组 | 目录班号 | 注册人次 | SCH |
|---|---:|---:|---:|---:|
| 可追溯教学归属的组 | 7 | 9 | 1,141 | 3,378 |
| 只给开课口径的组 | 3 | 4 | 185 | 740 |
| 合计 | 10 | 13 | 1,326 | 4,118 |

三组有交叉开课。C171 分两个代码招收 19、33 人次，教学归属均为 Landscape Architecture & Environmental Planning。Chemistry C130 和 Molecular & Cell Biology C100A 两代码同班，分别 25、176 人次，按教学归属各得半个班。另有 C139 两代码分别 12、44 人次，只有开课口径。交叉开课不产生两次独立的课室需求。学生在其中一个代码下注册，不能把两代码的注册量相乘或据此产生两门课共同选课边。

本科级示例合计 14 个授课角色，同一人在不同教学组中可能重复。在可核算的 7 组中，归入开课系以外的教学量来自 Theater 39、Biology 1A、American Studies C171，分别为 13、456、19 人次，共 488 人次、1,451 SCH。体现的是教学资源跨系归属，不能据此确定跨学院选课的学生人数。该文选例旨在解释规则，不可外推成全校比例，亦不适用于校准 2026 年的实际分布。

## 接口与核对

[examples()](berkeley_credit.py) 默认读取 [JSON](berkeley_credit.json) 的本科级组。include_graduate=True 会同时返回研究生级。每个组的 listings 和 pay_roles_pct 分别列课程与匿名授课角色的学术支付单位。空字典代表明确无学术支付单位，整个数组为 null 代表未披露支付信息。字典内 null 仅说明比例未披露。可从单位匹配唯一确定归属时无需假设比例。

allocate(listings, pay_roles, contact_minutes=...) 处理一个班或两个各占一半班次的已确认联合班号。按开课口径，各代码各计一个班，分别累计注册人次、SCH。按教学归属口径，组共计一个班，人数和 SCH 保留各代码实际分量。每个代码先按实际授课角色等分，若提供已知的接触分钟则按分钟比例。仅有一个学术支付单位时计给该单位，有多个且包含开课系时计给开课系，多个且没有匹配时按支付比例，明确无学术支付单位时计给开课系。支付归属未知的组保留开课账本，教学归属置空。函数仅对明确列出的整百分数支付比例、整数接触分钟以及整数注册人次、SCH 开放。未覆盖更多别名或其他分账类型。

listing_units 和 credited_units 为两种口径分单位的汇总。flows 是开课到教学归属的分项，values 依次为班次、注册人次、SCH，使用有理数字符串。Biology 1A 保留三人等分的精确 1/3 和 2/3。八个公开归属示例（含 292）逐组核对校方结果，两种口径分别守恒。网页段落序号从零起，source_paragraph 指向人数或学分。脚本按段提取数值并用所选原文段落的摘要锁定人工核对的支付规则和分项，网页更改时需重审。progress_rows() 仅输出真实局部参考证据。

~~~sh
python -B -m university.census.faculty_detail.extension.berkeley_credit check
python -B -m university.census.faculty_detail.extension.berkeley_credit replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_credit.py -q
~~~
