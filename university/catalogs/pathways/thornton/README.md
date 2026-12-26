# USC Thornton 本科培养图、开课学期标记和成对规则

[音乐学院要求清单与培养图](https://music.usc.edu/students/requirement-lists-courses-plans/)标明应先确认适用目录年度。2026-12-26 核对本科栏，按每行最新列取证。27 个本科表格的 55 个链接去重后是 18 张四年图与 17 张对应要求表。管弦乐器有多处共用文件，流行音乐的普通与歌曲创作两图共用一张要求表。四年图均明确给出年级和秋春学期。

|目录年度|四年图|要求表|原目录 ID|学期栏|两格以上具名课号或明确任选|图中单课号格|
|---|---:|---:|---:|---:|---:|---:|
|2026|17|16|11|136|129|600|
|2025，仅[管风琴](https://music.usc.edu/wp-content/uploads/2025/05/BM-MPOR-4-year-plan-20253.pdf)|1|1|1|8|8|32|
|合计|18|17|12|144|137|632|

[学校目录](https://www.usc.edu/majors-minors/)中该院 16 个 ID。合唱一栏标题同时写 BA 与 BM，两份最新 PDF 的标题均只写 BM，未把该组数据归给 BA。音乐 BA、音乐产业 BM 及录音室吉他 BM 也未找到对应最新表。音乐产业 BS 单列，爵士吉他方向未归入录音室吉他。乐器共用图不重复计算 ID 或学期栏。

## 可重现的差异检查

144 栏内的单位数与栏尾合计全部一致。968 个位置中，明确课号 632 个、任选 6 个、类别 284 个、斜线待核 14 个、条件选择或菜单 5 个、演出等事项 27 个。后者 13 个明确为零，14 个未列单位，未把空值变成零。110 处明确标为个别指导，没有据此推算人数、指导时长或老师工时。

* [爵士研究基础图](https://music.usc.edu/wp-content/uploads/2026/05/BM-Jazz-4-year-plan-20263.pdf)的八栏合计 130，标题注明 132。[古典吉他要求表](https://music.usc.edu/wp-content/uploads/2026/05/BM-Classical-Guitar-Req.-List-263.pdf)的分组标题合计 134，毕业合计 132，吉他分组标题 26、行内数字合计 24。[音乐产业要求表](https://music.usc.edu/wp-content/uploads/2026/05/BS-Music-Industry-Req.-List-263.pdf)的分组标题合计 129，毕业合计 128，其中音乐产业分组标题 54、行内数字合计 53。分组与选择关系可能重叠，以上均只报告源内数字的差异。
* [合唱图](https://music.usc.edu/wp-content/uploads/2026/05/BM-MUCM-EVEN-4-year-plan-20263.pdf)中 MUCM 320 在大二和大三的春季都加粗，图例规定加粗课隔年开设、应在列出的学期修读。[对应要求表](https://music.usc.edu/wp-content/uploads/2026/05/BM-MUCM-Req.-List-263.pdf)仅有一次，学期写春。未删除任何一处，也未把两处都当成硬约束。共 17 个培养位置有加粗及图例依据。
* 只比较两表完全相同的单课号，且要求表给出单一季节的情形。106 个位置中 7 个季节标记不同。MUJZ 350 在三份爵士图中均为大三春，要求表为秋。[爵士声乐图](https://music.usc.edu/wp-content/uploads/2026/05/BM-Jazz-Voice-4-year-plan-EVEN-20263.pdf)的大一春 MUJZ 141a 同样如此。另三处为低音提琴、钢琴和中提琴与大提琴共用图的 MUCD 348。没有据 后缀 相似度或课名强行并号。可查 [audit.json](data/audit.json) 中的 file、sheet、行坐标、年级及格号。
* 假设 2026 秋入学，古典吉他四处加粗位置的推算日期与要求表明确写出的 2028 秋至 2030 春四个日历标签一致。25 处可按单课号核对的先修关系都能在更早的栏找到对应课号。这里只核对顺序，不判定成绩、资格、入学时间或未来实际开设。

## 规则与用法

[音乐产业图](https://music.usc.edu/wp-content/uploads/2026/05/BS-MUIN-4-year-plan-20263.pdf)规定大一两个学期各有一格，MTEC 176 和音乐素养类要对调。调用 `music_industry_variants` 得到两个相联方案，不会重复安排同一门。其余条件见 [conditions.json](data/conditions.json)，包括 MUIN 410 与 420 可由 BUAD 307 替代、[作曲专业键盘分级](https://music.usc.edu/wp-content/uploads/2026/05/BM-MUCO-Req.-List-263.pdf)、声乐合唱范围和转学分限制。23 组复核注释只覆盖选定规则，引用原始 PDF 文件和页面 y 坐标。

音乐产业技术课 8 单位的局部试算只用明确列出的非 ab 合并标签，每个课号至多一次。没有任何先修信息时返回 255 个恰好达标组合及所需证明。若已知没有满足所列先修的证据，保留 35 个不依赖表内先修的组合。不会把正在组合的另一门同修课视为已修。未检查目录中其他先修条件或重修上限。

```python
from university.catalogs.pathways.thornton import records, rules

p, = [p for p in records.load_paths(year=2026) if p["name"] == "Music Industry (BS)"]
for choice in rules.music_industry_variants(p):
    print(choice["mtec_176_in"], choice["terms"][:2])
print(next(rules.technology_examples(prior={"MTEC 175", "MTEC 176"})))
for t in records.term_options(1, "fall", catalogue_year=2026):
    print(t["id"], t["items"])
```

## 提取与边界

[来源](data/sources.json)逐链接保留索引行号、表行号、适用年度和原始摘要。按 PDF 文字基线及字号标识重建左右栏与跨行内容，保留原课号后缀，字体为 Wingdings 的符号与字母后缀分别处理。按文字和图面核对了爵士研究、合唱、音乐产业和古典吉他等部分关键差异。没有逐页视觉复核全部文件。培养图本身不提供分班时刻或学生实际共选。

[要求表数据](data/sheets.jsonl)保留 148 组标题、420 行带开课学期标记的单位数与单课号、范围、类别或菜单，保留原表 `FaSp`、`Fa/Sp` 等不同标记。29 行含可解析的先修标签，另列建议准备条件。附加标签不继承相邻行的学期。行内单位数可能按多学期合计、括号内替代方案或整个菜单统计，不可逐行视作必修。没有把年级从这些学期标记倒推到培养图外的课。

```sh
python -B -m university.catalogs.pathways.thornton.records
python -B -m unittest university.catalogs.pathways.thornton.test_music
python -B -m university.catalogs.pathways.thornton.source --fetch tmp/catalogs/music-next
python -B -m university.catalogs.pathways.thornton.records --raw tmp/catalogs/music-next --out tmp/catalogs/music-next-version --reviewed YYYY-MM-DD
```

后两条另需 lxml 与 PyMuPDF，使用新目录并替换核对日期。第二次从原文件提取的结果摘要与首次一致。文件内容变化时先复查条件和版式，重新核对过的版本才能更新注释摘要。原始资料只在本地临时目录，离线验证不读取它们。
