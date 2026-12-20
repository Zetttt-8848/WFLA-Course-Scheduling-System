# 四校院系培养规则与分期证据

[数据](data.json)中 schools 按学校域名索引，programs 连接既有招生目录，四校共五个 ID。每校 sources 含原始响应 SHA-256、URL、访问日期和版次。规则来自章节人工核对，样表、计划课号和班表按源 HTML 结构提取。人员、联系方式及课程描述不进入结果。四校的 degree、年级与学期单位保留各自口径，不换算学分或假设跨校互认。状态为 reference_only。

## Harvard | 计算机科学

[院系要求](https://csadvising.seas.harvard.edu/concentration/requirements/)按 Basic、Honors、Joint、MBB 四列保存，null 表示该表未列此项要求，列间不同，类别可能交叠。不能按列机械求和。独立的[样表示例](https://csadvising.seas.harvard.edu/concentration/courses/sample-schedule/)以 Fall 2021 要求为基础。五张示例表各覆盖四个年级，共 62 格、30 个不同课号，两条联合方向路径分开。按 table 和 row 从 1 起复核，semester 与显式学年和学期交叉验证。one_of 仅一格有两种选择。保留分级和选课计分提示，未证明该学季一定开设。

## Duke | 计算机科学

[BS](https://cs.duke.edu/undergraduate/degrees/BS) 与 [AB](https://cs.duke.edu/undergraduate/degrees/BA) 在 2026 秋起入学时采用不同 AI 要求，标称专业最少 15 与 11 单位，两种学位总量均至少 34 单位。BS 单列高数替代、需审核的离散数学替代时间限制、2027 春限定专题。历史页面单列 2019 至 2026 秋前入学者的部分规则。未穷举旧版、课程替代和跨专业资格。

[2026 秋院系表](https://cs.duke.edu/classes/2026-fall)的 54 条是 article 中的 p，序号从 1 起，52 条列有时段和地点。[注册处编号指南](https://registrar.duke.edu/registration/overview/)将 100–499 归为本科课程，共 32 行，其中两行 A 后缀异地课未列时间。0–99 单列一行特殊编号，500–699 共 17 行可对高阶本科生开放，700–999 共四行研究生课。12 行含 L 或 D 后缀，不自动推断附属实验或讨论时段。保留班号前导零，TTH 写 TR，时间为当地 24 小时。COMPSCI 270 与 270L 等保留源标签差异。无实际注册、开课结果或跨班组合证据。

## Princeton | 计算机科学

[院系要求](https://www.cs.princeton.edu/ugrad/undergraduate-degrees-requirements)按 A.B. 与 B.S.E. 两个目录 ID 对应。申报时点分别在二年级和一年级春季，均需至少八门有成绩的院系课。A.B. 总量栏同时出现未标年 31 和按毕业届别列明的 33、34，未给 31 另配届别。按毕业届别保留[独立研究与论文要求](https://www.cs.princeton.edu/ugrad/getting-started)，含 2026、2027 届与 2028 届起的差异。系统、人工智能、理论以及广度选项按校方明列课号保存，广度列表自述为 2024 年 9 月口径。

[计划开课页](https://www.cs.princeton.edu/ugrad/planned-course-offerings-2026-27)在 2026 秋与 2027 春各列本科 21、研究生 6 个课号，各含本科独立研究或论文 5 个。按 article 内段号及每组从 1 起的序号定位，星号只表示独立研究或论文。没有上课时段、开班或名额承诺。

## Virginia | 经济学

[BA 申报条件](https://economics.virginia.edu/overview-major)与第六学期末保留资格、毕业条件各自独立。ECON 3020 属毕业必修，未列入第六学期末那组课。[微积分变更](https://economics.virginia.edu/calculus-requirement)自 2024-08-01 生效。[四个选修方向](https://economics.virginia.edu/concentrations)共有 39 个一般菜单位置，另列两个双专业特例。可选多个方向，方向间不得共用课程。金融经济学的两门 CGBM 各 1.5 学分，可分前后半学期修，不能当经济学选修。公共政策需注意 ECON 4880 名额及申报阶段。只编码列出的门槛，不代替先修审核或学位审计。

## 复现

前两项为标准库离线验证。第三项依赖 lxml，新目录的原始 HTML 仅用于本机复核。来源版本变化时停止重建，另外审核。应用可调用本目录 records.load_profiles()。

```sh
python -B -m university.catalogs.pathways.departments.records
python -B -m unittest university.catalogs.pathways.departments.test_departments
python -B -m university.catalogs.pathways.departments.records --fetch --out tmp/catalogs/departments-review.json
```
