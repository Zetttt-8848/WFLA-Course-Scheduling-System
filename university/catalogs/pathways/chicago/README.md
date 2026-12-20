# 芝加哥大学计算机科学 | 2026–27 四季系级课表

[系级总表](https://course-info.cs.uchicago.edu/guavaE/undergrad/index.html)通过页面脚本列出跨层次、跨院系的 196 条记录。按源表的 sectionID 计 196 个班，offeringID 计 155 个开课条目，含 131 个不同的完整数字课号。两行课号带 xxxx。[系里标注](https://course-info.cs.uchicago.edu/)冬季、春季为预览。夏季和秋季是官网列示的课表，查询时已经历相应学期，但没有追踪实际授课、撤班或到课人数。[注册处](https://registrar.uchicago.edu/faculty-staff/catalog-schedule-production/schedule-of-classes/)另有可变的实时选课表，此处未接入。无校方合作、注册操作、排课实施或个人选课权限的证据。

[候补规则](https://cs.uchicago.edu/academics/cmsc-waitlist-info/)将 CMSC 的 1xx 和 2xx 归于本科，3xx 归于研究生。仅用这一规则匹配 CMSC 完整数字课号。106 行属于本科候补课号范围，52 行对应研究生，另有 38 行待定。源数据只有 30 行有明确 isGrad 标记，其余值为空，不能由此倒推出本科。学生年级、实际资格、跨列课程的其他班次均未知。

|学季|全表行数|本科行|本科有效主时段|同时列有教室|本科实验或讨论条目|其中列有教室|
|---|---:|---:|---:|---:|---:|---:|
|2026 夏|10|9|8|7|0|0|
|2026 秋|61|31|31|31|54|54|
|2027 冬预览|63|37|37|1|49|4|
|2027 春预览|62|29|29|0|0|0|
|总计|196|106|105|39|103|58|

## 记录与建模边界

* [来源及规则](data/coverage.json)用 sources 存储原始响应 SHA-256、访问日期和 URL。program_id 只关联目录的 Computer Science 一个专业，BA 与 BS 是两条路径。[2024–25 修订](https://cs.uchicago.edu/academics/undergraduate/new-cs-major-requirements-in-ay-2024-25/)下 BA 14 门、BS 15 门。BA 的八门选修至少覆盖五个领域，每门限计一个领域。BS 的三门方向课、核心系统、机器学习等单列。在读者可能沿用旧版。[FAQ](https://cs.uchicago.edu/academics/undergraduate/cs-major-faq/)的第三学年首季前修读理论课是建议，分级后的理论替代组合另列。[荣誉政策](https://cs.uchicago.edu/academics/undergraduate/revised-policy-for-honors-in-the-cs-major/)对 2026–27 起入学者另设门槛。没有完整四年逐学期样表。
* [领域](data/areas.jsonl)以 [本科课程归类页](https://course-info.cs.uchicago.edu/static/combined-designations.html) 的 ul 和 li 各自从 1 起定位。138 项包括获批论文、停止开设标记和旧制类别，80 个不同完整课号与本期表按课号直接相交 51 个。无明确版次。部分文字仍按旧制，不自动套用旧制排重规则。七个方向另列入口课，Miscellaneous 作为广度领域。跨列、多个选项或重复出现的 HCI 入口课不得自动重复计数。
* [课表](data/sections.jsonl)的 row 按 data 来源的 courses 数组从 1 起，section 与 offering 为公开源表编号，不作永久班级标识。main 及 labs 建议按本地 24 小时、周一至周日 MTWRFSU 解读，未附有效周次。Su 转 U，S 保留周六，00:00–00:01 共 15 个疑似占位项单列，排除在 timed 外。TBA 为 null。实验或讨论按源字段分号拆行，未证明必选、可互选或具体组合权。无条目仅表示未列出。cross_listings 是同班行上的课号提示。
* limit、targetLimit、roomSize 各自保留，不能代表实际人数或空位。2027 春 CMSC 22900 的 section 13012 标注上限 60、目标 60、教室容量 10，教室待定，需向系里复核。prerequisites 与 antiRequisites 仅提供原字段出现的完整大写课号、关键词索引，可能包含替代、排斥、建议、豁免或未识别的缩写，不生成硬约束。四门入门课的 any-of 规则逐条核过原字段。
* 该层仅为 reference_only，未接触学生、人员或候补记录。提取器按字段白名单保留结构化事实，课程脚本只在内存作 JSON 解码，跳过姓名、联系方式、人员 ID、描述和备注。未发布原始页面。

## 复核

仓库根目录运行以下命令。前两项只依赖标准库。第三项需 lxml，HTML 缓存仅供本机复核，外部页面如发生变化需逐项重审后另发版本。输出目录必须不存在。

```sh
python -B -m university.catalogs.pathways.chicago.records
python -B -m unittest university.catalogs.pathways.chicago.test_chicago
python -B -m university.catalogs.pathways.chicago.records --fetch --out tmp/catalogs/chicago-review
```
