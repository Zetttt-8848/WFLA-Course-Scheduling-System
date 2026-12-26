# Cornell 本科项目要求与学习方案

2026-12-26 按项目冻结的 91 个 [Cornell 目录主 ID](../../programs/cornell.edu.jsonl) 逐项复核。[Business Analytics (BANA-MS)](https://catalog.cornell.edu/programs/business-analytics-bana-ms/) 明确为硕士，保留其原 ID 与排除依据，不计入本轮本科成果。本科范围 90 个，均有可追溯补充证据，82 个有至少两个课号组成的独立清单。新旧分母分开，累计台账仍按原 91 个 ID 核算。此前的 [14 份工程学院示例](../engineering/README.md) 另存，本批不根据学期序号给那些示例指定年级。

## 如何阅读数据

* [核对结果](data/coverage.json)涵盖 89 份项目页与 [Earth and Climate Sciences 系方指南](https://www.duffield.cornell.edu/eas/degree/earth-climate-sciences-bs-requirements/)。[校方主目录](https://catalog.cornell.edu/)与[另一校方目录入口](https://courses.cornell.edu/)在检索中均显示 2026–2027 学年，其中两站各支持 63 和 26 份题名、学位及地址后缀完全相符的项目页。页面单独的适用届别留空，不能由入口年份推断。
* 84 页同时记录 CIP、HEGIS 和 NYSED 代码，保留前导零。6,354 个课程或类别行中有 4,872 行含可读课号。独立课程表观察到 2,467 个不同完整课号，计数剔除嵌入文字的提及。专业要求中可能同时列出学院公共要求。234 个带选择数量的行中，188 个紧接课号。只按原页连续行标记可见选项，表头、考试抵免或未明确的选项会中断该段。每个 `menu` 只是供核对的一段，不能把前几个课号当作完整菜单、同等替代或必修集合。
* [额外核对](extra.py)记录九个课表稀疏专业的最低学分、成绩或语言等局部规定。例如 [Italian](https://catalog.cornell.edu/programs/italian-ba/) 的两门课注明秋春季节，课程可有等价替代。仅有提供季节的课程没有对应固定年级或实际开班记录。
* [Architecture (BAR)](https://catalog.cornell.edu/programs/architecture-barch/) 是五年制样表。十个学期的 156 总量包含 154 学术学分及 2 非学术体育课单位。第四年的选址说明单列，不占课程位置。课程表中第一至四年均有课号只能说明达到该统计指标，不宜称为四年制专业。
* [Physics (BA)](https://catalog.cornell.edu/programs/physics-ba/) 为八学期示例，首学期 8–9，整表 54–55。第三年春和第四年两个学期有未印学分的方向课格。第四年春的印刷小计 0 与未标学分的格同时保留，不推断这学期不用上课。两张表均通过学期总量与表尾总量校核，18 个学期中 15 个可核实行和。用 `item_level_check=True` 限定到全表行和均可核的样例。
* [ECS 部门规则](earth.py)适用于工程及农业学院的两个 BS，未延伸至 BA。达到专业准入与维持良好状态的 GPA 界线分别为 ≥2.3 与 >2.3。概览列三门核心、五门方向和一门野外课，分方向页各列四格核心，均含单列的导论。保留两种表述，专业手册优先。四个方向共 50 个菜单格，保守筛选暂缓四格，其中 EAS 2400 低于概览的 3000，EAS 4710 在同方向兼列核心，另有两格共用一个标题。海洋方向按原文保存 AS 3555。未确定其是否误植，不改成其他课号。气候、环境、地质及海洋分别余 792、1,287、792、126 种五课号子集。筛选没有证明任何组合获准注册或存在足够班次。

## 复算与来源边界

```powershell
python -B -m university.catalogs.pathways.cornell.records
python -B -m university.catalogs.pathways.cornell.records --name "Physics (BA)"
python -B -m unittest university.catalogs.pathways.cornell.test_cornell
```

```python
from university.catalogs.pathways.cornell import earth, records
terms = list(records.term_options(1, "fall"))
possible = list(earth.menu_options("climate"))
```

`programs()` 遍历 91 个 ID，`pages()` 读取 89 个题名匹配的项目页，`load_paths()` 只读校方样表。`support()` 和 `progress_rows()` 用于累计核对。学分以校方标注为准，与时长和课堂占用无直接换算关系。实际排课须另核入学届别、选项资格、联选要求、开课目录、容量与时段。

采用公开检索所见的校方原网址，无法取得完整原站字节，`originals_sha256=null`。仅发布结构化事实、网址与定位，不分发原文。清单行号是检索结果正文起算的 1 基位置。[系方方向](earth.json)内行号是公开页面提取文本的行号。网页变化后还须按页面上的对应方向与栏目核实。检索可能不含全文，统计不代表完整学位审核。

对合法持有的同版检索结果，按 `profile/sha256(来源URL).txt` 保存完整标题与括号内 URL、检索元信息、正文各行。每个配置按原校方网址限定检索，1–3 对应主目录，11 对应另一校方入口，检索词见 `proof.QUERIES`。运行 `records --from-index 目录 --out 新目录` 可重新投影。每专业仅用一个结果，不拼接不同版本的学期。手工核对和网页抽取独立保留，版本校验按 LF 计算。
