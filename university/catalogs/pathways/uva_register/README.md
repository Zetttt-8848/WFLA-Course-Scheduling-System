# 弗吉尼亚大学两学期工程与基础科学分班

2026-12-26 按学校公开索引核对。这里的“本科”取[注册处编号规定](https://registrar.virginia.edu/faculty-staff/course-numbering-scheme)中 1000–4999 的课程层次。没有按课号推断实际选课者年级、专业或在读人数。表中的课程时段来自校方 Hoos’ List，保留页面上所见的学期，未假定登记仍开放或已实际授课。

|学期|组内本科班记录|仅计独立学习|仅计其他无时段班|可定位到时间的班|其中零学分|其中多时段|时间行|其中单日|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|[2026 秋](https://hooslist.virginia.edu/1268/Group/CHE)|966|339|17|610|108|43|688|39|
|[2027 春](https://hooslist.virginia.edu/1272/Group/CHE)|1011|352|9|650|132|52|740|65|

每季查 13 个组。APMA、BME、CHE、MSE、STS、Chemistry、Physics 查至首个研究生课号或组末（`undergrad_prefix`），其余 CEE、CrossDisciplinary、ECE、EngCompSci、MAE、SystemsAndInformationEngineering 查组内全部公开标题（`group`）。多学科组只取各自符合本科编号的班。分母限所查范围，不将没有出现在这些组内的院系或课号视为未开课。两季可定位课号分别 219、225，交集 112、并集 332。交集不说明同一教学计划、班号或相同先修条件。另有 [数学系独立批次](../uva_math/README.md)，MATH 与 APMA 不合并。

## 接入

~~~python
from university.catalogs.pathways.uva_register import records
fall = list(records.sections("2026_fall"))
spring_clocks = list(records.meetings("2027_spring"))
~~~

按 `school_id, term, class_id` 识别一班。`section` 是带前导零的教学班号。`course` 适合与同校课程格的具体课号精确匹配。`component`、`units` 和 `capacity` 为该班的教学形式、标示学分及名额分母。`combined_capacity` 仅保存括号中的第二分母，不能与第一分母相加，也未据此推断共享组。2026 秋有 4 个标示 0 容量的班，原样保留。未使用注册人数、余位、教师、教室或学生记录。保留分母不能证明一个新生可以选上这个班。

时间以校园当地时间表示，周一至周日依次为 MTWRFSU。`first` 与 `last` 是显示日期边界，未扣校历停课日。`single_date=true` 只使用该天，例如秋 CHE 3610 除周一三五外还有 10 月 8 日、11 月 19 日两个周四晚上。春 ENGR 1020 的 19 班各另有 5 月 5 日 14:00–18:00。不能把这些时段当成每周上课或自动断为考试。化工 CHE 4491 的 0 学分项是讲课，3 学分项是实验。页面有两类班不足以证明任一实验班都能与某一讲课班关联。

## 核查与再提取

~~~powershell
python -B -m university.catalogs.pathways.uva_register.records
python -B -m unittest university.catalogs.pathways.uva_register.test_register
~~~

[来源索引](data/sources.json) 逐页给出 URL、核对范围、截止行、只计数部分和字段投影指纹。公开检索视图可读，未取得原网页字节，原件 SHA 留空。行号是当次索引中的定位辅助，重排后请按学期、学科、课程及班号定位。按页分母和输出摘要见 [coverage.json](data/coverage.json)。本地校验不依赖网络。

如另有同版、获准使用的公开字段副本，可在新目录执行 `python -B -m university.catalogs.pathways.uva_register.records --raw 输入目录 --out 新目录 --reviewed YYYY-MM-DD`。按来源键提供 UTF-8 JSONL，每行 `[key,{"url":url,"status":"group 或 undergrad_prefix","checked_through":n,"rows":[[行号,null,字段],...]}]`。只接收 [source.py](source.py) 列明的字段。处理索引时须核对查阅范围内的行号连续、重复窗口一致，并按原顺序投影以下字段。

1. 学期标题、`subject=CHE` 等学科、独立一行的本科课号。
2. 班号五位、教学班三位、形如 `· Lecture (2 Units)` 的教学形式和学分，容量转为 `capacity=55`，有第二分母时追加 ` combined_capacity=75`。独立学习和其他无时间项只保留教学形式与学分这一行，计数后不发布其学分。
3. 日期行与紧随的时钟成对保留，例如 `Aug 25 - Dec 8`、`Mo|We · 9:00 AM - 9:50 AM` 或 `Oct 8`、`Th · 7:00 PM - 9:00 PM`。单独的 TBD 可投影为 `mode=TBD`，不解释其含义。每个日期都必须有自己的时钟。未知字段、单日星期矛盾、学期错配和不完整时段会拒收。

没有为缺少的登记资格、实验关联或可用座位赋默认值。由课程级样表连接到这里作选择实验时，需另列这些假设。
