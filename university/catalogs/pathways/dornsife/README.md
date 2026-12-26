# USC Dornsife 本科四年示例

[校方本科咨询索引](https://dornsife.usc.edu/advising/sample-course-plans/)提供四年安排示例，明确要求按转学分和个人计划调整。按页面顺序从零起编号，排除 0、1 两个空白工具及指南。其余 2 至 132 共 131 份公开 PDF 全部可读，156 页全部识别出四学年八个秋春列。每页按一个完整方向或条件方案保存，不能把不同页的备选课拼成同一份注册申请。

| 口径 | 全部 6 个学年版本 | 仅 2026–27 |
| --- | ---: | ---: |
| 样例页 | 156 | 117 |
| USC 目录主 ID | 93 | 93 |
| 同页一至四年各有具名课号的 ID | 52 | 51 |
| 课程或要求格 | 5,085 | 3,813 |
| 带课号格 | 1,886 | 1,349 |
| 不同课号（保留原有字母后缀） | 370 | 354 |

[汇总](data/coverage.json)按 USC 招生目录 207 个主 ID 做关联。93 是这些公开样例成功匹配的 ID 数。本批材料包含早年入学的旧路径，不能用 156 代表现行专业数。四年具名指标也包含 WRIT 和 GESM。剔除这两项后，全版本合并仅有 43 个主 ID 至少有一页四年各有课号。单张表的 128 学分是页脚总数，只有 117 格直接标出学分，不给其他格平摊。混合口径下的样例数量不证明任何学生选择、席位、实际开班或毕业可行。

## 阅读方法

- [来源](data/sources.jsonl)保留原件校方 URL、SHA-256、UTC 获取日。0 为索引本身。课程表页用 `ref` 加一基 `page` 定位。`listing` 是目录标题。`edition` 取表内校方目录学年，`updated` 取该表修订标记，不从网址的上传月份推断。部分旧制方案在 2026 年更新，仍须用原适用届别。英文专业的写作和文学方向归于同一招生 ID，保留方向字段。生物学、天文、语言、计算课程入口、数学先修起点及其变体见 `variant`。
- [结构化位置](data/paths.jsonl)的 terms 从一年级秋季起，列顺序为一秋、一春、二秋、二春、三秋、三春、四秋、四春。row 从 1 开始，自上而下。提取时检查列宽、每格边界和表头，不使用 PDF 的全文先后顺序推学期。遇后画的不透明图层完全挡住旧标题时只采用可见标题。比如第 13 份的原文层含另一专业旧字样，显示标题与索引均为 Contemporary Latino and Latin American Studies。对第 13、38、64、77 份抽看过部分页面，其他采用标题、几何和规则检查。
- `one` 是同格列举的备选课号。`one_group` 保留并列课程的组合，例如实验 463L + 467L。`shared_label` 是同一编号前的并列科目。`partial_options` 表示还有未具体指名的其他选择。斜线以页面写法为准，实际等价和注册关系待核实。`number_bounds` 的上限未知可为空。300 级与 300 至 499 等范围不转成单门课。`ge_mentions` 只记录提到的类别，不推定可重复计入或每个选项都满足。科目后缀不推断，例如第 76 份的 120/121L 只按 120、121L 分开。
- `season_note`、`by_option`、`only`、`parity` 表示格内可读的开课季节提示、分选项提示、是否出现限定语和自然年奇偶。样表未提供真实周时段。奇偶核验只对明确标明入学年奇偶的表进行，秋季从入学年开始，每个春季的自然年再加一。三个 Maymester 格仍保留原图位置，在 `term_options` 中单列为 `separate_sessions`。每格有两种可选学分与连续区间由 `unit_range` 区分。无明确数值省略 units。
- `notes` 只转录选定脚注。必须检查跨期关系。[Human Biology BA](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2026/09/Human-Biology-BA-2.pdf)将同一门 HBIO 120 放在两个可能学期。生物科学入门 193 与 194/199 有选一或两边都取的规则。[Quantitative Biology BS](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2026/09/Quantitative-Biology-BS-1.pdf)第 1 页有 CSCI 102 先修及豁免条件，第 2 页从另一条计算路线进入。58 页带至少一项结构化脚注，剩余脚注需看原件。`repeated_positions` 保留同一单课重复出现的位置，不能据此认定重复修读。
- [生化](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2026/09/Biochemistry-BS-2.pdf)四年级春季格列 CHEM 430 限秋和 432 限春，保留两种提示供筛选。这些备选不能视为需要同时选修的课程。

## 待复核

8 页有 9 条警示。除专项检查外，不代表所有其他格均已核实。

1. [天文学 BA](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2026/09/Astronomy-BA-3.pdf)第 1 页三年级秋第 2 格 PHYS 163L 标春季限定，脚注写秋季。第 4 页奇数年起读，三秋及四秋各出现 ASTR 400，四秋处于偶数自然年，和图内奇数年秋季限制相冲突。
2. 第 16、18 份旧英语方案的同格 ENGL 262 重复列举，去重后保留警示。不推定缺项。
3. [Data Science BA](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2026/09/Data-Science-BA-Adjunct-Major-3.pdf)是附加专业。现行三页及旧制一页的课程编号均按 DCSI 351 保留，不代换为其他前缀。现行第 3 页标题 TAC 116 与表内首学期 TAC 115/116 有范围差异。

## 使用与复现

```python
from university.catalogs.pathways.dornsife.records import load_paths, term_options, repeated_positions

paths = load_paths()
choices = list(term_options(1, "Fall", start_year=2026))
repeated = {p["id"]: repeated_positions(p) for p in paths if repeated_positions(p)}
```

默认使用 2026–27 版且排除有警示的整页，`include_review=True` 可查看，`edition=None` 可取全部版本。start_year 只检查明示的秋季入学年份条件，不代替学籍判定。

```powershell
python -B -m university.catalogs.pathways.dornsife.records
python -B -m unittest university.catalogs.pathways.dornsife.test_dornsife
python -B -m university.catalogs.pathways.dornsife.records --fetch --out tmp/catalogs/dornsife-check
```

离线验证只需标准库。重新抓取和处理需 lxml 与 PyMuPDF（本次 1.28.2），每站单线程限速，原件仅放本地 tmp/catalogs/pathways。使用已有缓存可省略 `--fetch`。若来源内容变化则停止，不能把只适用于这批文件的手工规则套用到新学年。仓库文本摘要统一换行。
