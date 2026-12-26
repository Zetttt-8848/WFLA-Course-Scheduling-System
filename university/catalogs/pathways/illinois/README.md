# Illinois Urbana-Champaign 2026–27 专业表与学期组合

[校方本科项目索引](https://catalog.illinois.edu/degree-programs/undergraduate_index/)在本库含 194 个主 ID，对应 186 个原始网址。**本批 182 个 ID 有补充证据，173 个有具名课程清单，178 个有培养样表，176 个在样表中能读到年级与课号，124 个至少一张表的一至四年分别出现课号。** 其中有重复指向同一课程表的目录项。只衡量查证覆盖。课程意愿、开班、实际选课、资格与席位均未测。

## 分母及关联

[逐项缺口和摘要](data/coverage.json)保留没有样表的 16 个目录 ID，其中 12 个未取得足够的对应证据。221 个有结构标记的校方页面含 50 个方向页。另据[自拟专业方案](https://catalog.illinois.edu/undergraduate/las/individual-plans-study/)给 BALAS 与 BSLAS 两个 ID 保留一般主辅课程合计 51–70 学时、毕业最低 120 学时以及第五学期结束前提交计划的要求，此项没有清单或表格。

1. 按目录链接关联，保留旧目录名称、学位、学院、ID 与当前专业标题。路径相同的 index.html 以同一网址处理。Kinesiology 的异常后缀与四条跨学院 Computer Science + Animal Sciences / Crop Sciences 本科和本硕网址按[同名本科](https://catalog.illinois.edu/undergraduate/aces/computer-science-animal-sciences-bs/)等逐个核对，映射规则见 [proof.py](proof.py)。方向页限对应目录的子路径并逐一检查专业标题，如[农业与消费经济学的消费经济与金融方向](https://catalog.illinois.edu/undergraduate/aces/agricultural-consumer-economics-bs/consumer-economics-finance/)。不将相似旧名或一条方向等同于另一个独立学位。
2. 9 个页面被多个 ID 引用，含 Biology 的 BS-IB 与 BS-MCB、规划本科以及双学位路径。按网页和表格编号统计每份样表一次，按目录 ID 查询时可找到相同来源。Urban Planning 的 BS + MFA 链接实际指向 Sustainable Design 与 Art & Design，前者暂不认领该表。单独的 Agricultural & Biological Engineering Sciences BS 所指为 BS 和 BSAG 双学位，也保留冲突。不同专业、不同方向和同一网页多表不拼接。
3. [既有 Grainger 批次](../grainger/README.md)是另一套咨询图。当前目录时间及条目不覆盖原图，也不替换既有[联选仿真](../../../illinois/README.md)输入。校方示例课程在建议学期未必开设。学生的适用目录年份及学分抵扣须另核。

## 表格语义

共 217 张带样例标志且至少有一个可定位学期的表格，216 张可关联主 ID。共 1,792 个可定位学期、8,863 个位置，其中 3,499 个含课号，出现 1,237 个不同课号。具名清单单独抽取 8,248 个含课号行，3,076 个不同课号。清单可能同时包括通识、替代、排除、建议或选修项。保留至少两个不同课号才算具名清单。任何行均不能仅凭出现就判为必修。

- `sample` 需要明确 Sample Sequence 标记，以及含项目和总学时的学期。截断片段可能只保留部分学期。没有标题证据的表格也保存供检查，但不计样表。
- `terms` 保留位置、年级、学期、学时及定位行。First / Second Semester 编为 1 / 2，未自动转为秋春。学期日期另查校历。第 1–4 年标准 8 学期结构有 197 张。另有[五年本硕项目](https://catalog.illinois.edu/undergraduate/engineering/aerospace-engineering-bs-ms/)、[六年路径](https://catalog.illinois.edu/undergraduate/faa/sustainable-design-bs-landscape-architecture-mla/)与[八年 BLS 示例](https://catalog.illinois.edu/undergraduate/las/liberal-studies-bls/)。BLS 本表第六年第三段标题为空，保留空学期。Computer Science + Education 表中缺年级标签，八段学期按位置保存。精算第三年和艺术教育第二年有重复标签，不按顺序改写。
- `kind` 中 one 指单一清晰课号，or_marker 与 and_marker 是相邻课号间的显式连接词，continuation 为跨行 or，review 表示存在条件或模糊关系，open 为未识别课号。标记不授权替代，不等于所有备选都要修。如[经济学样表](https://catalog.illinois.edu/undergraduate/las/economics-balas/)第一年两个学期分别出现 ECON 102 和 103 的备选，须结合必修清单避免同一门重复安排。
- 学时保留原值、区间、离散值、未知与需复核状态。0 学时项目仍保留。有 1,779 个学期的分项和与印刷数吻合，5 个仅区间可能重叠，8 个无法判定。全表总量计 200 张相等、14 张不相交、1 张仅区间重叠、2 张未知，涵盖片段和原总量差异。197 张在学期及整表两层都能核平，未据此推定表格完整、标签无冲突或学生毕业条件已达标。

## 复现与使用

2026-12-26 通过公开网页检索中校方页面的索引结果查证。检索限定 catalog.illinois.edu 正式本科路径及 2026–2027 Course Catalog 标题。沿用四组 profile 检索词，见 [proof.py](proof.py)。每份资料的 via 指出站内限定词所用 URL，url 指实际来源。若同页有两种检索片段，按明确样表、学期数、小时复核及来源长度选择一个完整投影，按标签数选择独立清单投影。不得接合彼此缺失的年份。来源是检索时的索引，缓存更新时间、原站当前字节及 SHA 未知，不能宣称实时全站抓取。

- [data](data/)保存课程号、学时及必要的结构标记，未保存课程介绍、网页正文或个人资料。字段行号指单条检索命中去掉标题及元数据后的文本位置，非校方 HTML 行号。复核时优先按标题、年级、学期、小计与课程定位。文件摘要按 UTF-8 及 LF 规范化，校验本库提取结果。
- `records.pages()` 按网址给出归属、审核搁置记录、独立清单和样例。`programs()` 返回全部目录 ID。`load_paths()` 按图输出，ID 数组为空者不可挂靠。`term_options(1, 1, exact_hours=True)` 只取明确一学年第一学期、该标签唯一且两级时数核平的例子。仍须另行处理年级、适用专业、同课重复、备选及未识别项。进度行由 `progress_rows()` 提供。

```powershell
python -B -m university.catalogs.pathways.illinois.records
python -B -m unittest university.catalogs.pathways.illinois.test_illinois
python -B -m university.catalogs.pathways.illinois.records --name "Economics, BALAS"
python -B -m university.catalogs.pathways.illinois.records --out tmp/catalogs/il-coverage-rebuilt.json
```

常规重放只需要 Python 标准库。如合法保留同版检索文本，可另以 `--from-index LOCAL_FOLDER --out NEW_FOLDER` 复查。每份命中放在 1–4 对应目录，文件名为完整来源 URL 的 UTF-8 SHA-256 加 .txt，第一行包含标题和括号包围的完整 URL，第二行为元数据，余下按检索行序。非同一检索限定网址时另附同名 .url 记录 via。原文不纳入公开仓库。索引可能截断或更新，新结果需独立核对，不能覆盖本版。
