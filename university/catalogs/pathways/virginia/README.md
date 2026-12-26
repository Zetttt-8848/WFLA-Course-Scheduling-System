# Virginia 本科专业证据与排课输入

2026-12-20 核查 71 个弗吉尼亚大学公开网页和 2 个单页 PDF，按原目录 `virginia.edu` 的 87 个主条目固定分母。[专业记录](data/programs.jsonl)能对应 64 个 ID，43 个有核对过的学分数，54 个在同一专业网页上有至少两个不同的课号。两个专业共用的语言文学页和两个共用的区域研究页仅记关联证据。其余 23 个暂缺，工程、教育、建筑学院及数学等在本轮未取得可提取的系页，不能据此判断学校是否有计划。Materials Science 指化学理学士的细分方向，与工程学院 Materials Science and Engineering 区分。

[校方页面索引](data/sources.jsonl)逐项记录 URL、原始字节摘要和采集日。[关联表](locators.py)明确目录名、来源键与专业页的关系。网页取 main 主区，去掉导航与页脚等。提取的 labels 是**页面提及**的完整课号，可能出自先修、替代、排除、辅修或荣誉路径。没有把它们一并当必修。major_plus_prereqs 的数字为专业部分，须另计先修。major_min 为专业下限。degree 为全学位要求。核对日期与学年独立，未公开届别保留空值。正式资格仍须查校方 Undergraduate Record。

## 排课输入边界

[21 份培养样例](data/paths.jsonl)来自 13 个主 ID。其中 11 个有按年级定位的课号，8 个在同一样例里四个年级各有至少一个课号。下表的行数包含学分占位、选项、说明，不能拿来估计门数或需求量。

| basis | 路径 | 时间格 | 说明 |
| --- | ---: | ---: | --- |
| semester | 6 | 46 | 本科年级与 Fall、Spring 都明确 |
| annual | 8 | 30 | 校方按年级列出，未拆分学期 |
| ordinal_semester | 6 | 51 | 法语按起点区分，三张有额外夏季或 J-Term |
| ordinal_term | 1 | 10 | BIS 序号制样例，20 个课程类别位，通常 3–4 年 |
| 合计 | 21 | 137 | 369 行，其中 227 行具名，150 个不同课号 |

- [行为神经科学 BS](https://psychology.as.virginia.edu/bs-behavioral-neuroscience) 的 8 学期样例逐行学分与学期总量相等，合计 120。普通神经科学只用本科要求页，研究生的入学年不参与。
- [生物 BA 2026–27](https://bio.as.virginia.edu/sites/uva-as-biology/files/2026-09/BA-Map-CY-2026-27_revised-September.pdf) 对应 2026-08-01 起声明者。校方留白未补齐，BIOL 核心池和 PHYS 讲课加 workshop 配对另存。两图均人工核对第 1 页，摘要不同须重新审查。两页把同号 BIOL 2100 写作 3 和 4 学分，物理示例与行为神经科学的 MATH 1310 也有差异。各图保留自身数字，不能据此改写同校统一学分。
- [化学](https://chemistry.as.virginia.edu/chemistry-major) 7 个年级表按标题、年份、原列表行定位。groups 内是组合，relation 区分择一、择二、整组列出、学分池与说明。credits_in_print_order 依原顺序记各学分或范围，不能逐课或按组下标盲配，尤其研究替代与 ACS 认证行。讲课实验顺序和一学期同修关系仍须核对。化学教育跨两行的 CHEM 4440 标记承接前行课号前缀。另有天文学 BA 三四年级的部分样例。
- [数据科学](https://datascience.virginia.edu/degrees/bsds/academics) 的专业第 1 年对应本科第 2 年。主课表不补入一年级的 DS 1001/1002。申请门槛与替代条件另存。校方列出 4 个核心方向、10 个协同方向，页面总述与细则对是否必须选核心方向有出入，天文方向列项也多于通则的 3 门。未强制把其中任一说法设为硬约束。
- [法语](https://french.as.virginia.edu/undergraduate)的每个样例独立累计 30 学分，预备课学分未标明。内容从 2025 秋开始有效。额外学段保留在相邻序号之间，不算固定学期或指定年级。
- [物理 BS](https://www.phys.virginia.edu/Education/Undergrad/bs-in-physics.asp) 应用方向样例第四年春 PHYS 3180、3630 和同页课程说明不一致，保留原码，默认查询排除该表。另有基础方向与 BA 两表。三表只列专业相关课程，皆有选修建议。
- [Human Biology](https://human-biology.as.virginia.edu/major-requirements) 的 PHS 3130 和 PHS 4050 秋春归属在同页次序相反。[规则子集](data/rules.json)分别存下两种读法，未放入学期接口。该文件也记录物理两学位的 28 行先修或同修说明、数据科学方向及其他专业的选定限制。规则为局部事实，未覆盖全部替代逻辑、荣誉要求或年级关卡。

## 离线复算与接口

```powershell
python -B -m university.catalogs.pathways.virginia.records
python -B -m unittest university.catalogs.pathways.virginia.test_virginia
```

```python
from university.catalogs.pathways.virginia.records import term_options, load_paths
examples = list(term_options(2, "fall"))
annual = [p for p in load_paths() if p["basis"] == "annual"]
```

查询仅返回已定位的样例，保留 program_id、unit_ids、原表和学分上下文。按年级、学期和 track 选定一条后仍需匹配实际开课、班别、时段与准入。没有将同校各图拼成固定需求。实际建模与验证数量均为 null。

重建可在安装 lxml 的环境运行 `python -B -m university.catalogs.pathways.virginia.records --out tmp/catalogs/uva-new --fetch`。缓存沿用 `tmp/catalogs/pathways`，两个 PDF 位于其父目录。已有本地副本可省略 --fetch。遵守 robots、校方访问状态与主机限速。网页或 PDF 变动会触发版本检查，不自动覆盖快照。仓库文本以 LF 校验，原始网页与 PDF 仅存本地。
