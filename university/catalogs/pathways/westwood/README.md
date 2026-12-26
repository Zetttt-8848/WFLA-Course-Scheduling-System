# UCLA 2026–27 本科培养结构

本批核对 2026-12-26 公开的 [General Catalog](https://catalog.registrar.ucla.edu/)。
**145 个本科页面里有 141 个列出课程树。** 另四个是自主设计专业，保留入学或专业政策信息。
[覆盖清单](data/coverage.json)含逐层计数、原始学位页哈希的引用、字段含义、人工核查条件和分母差异。
这些课程清单不提供分班、座位、个人资格或真实选课量。

## 两套口径逐项连接

[校方网站地图](https://catalog.registrar.ucla.edu/sitemap.xml)第 10 份文件中有 313 个指向 2026 major 的地址条目，
对应 310 个不同地址，包含研究生学位。按 BA、BS、BM 结尾，加上四类个人自拟和护理预执照的例外写法筛出 145 页，
逐一核实网页明示 2026、本科、专业、获批且已发布。96 BA、48 BS、1 BM。
[索引](data/index.json)保留所有入选地址的原行与 lastmod。它们是这份站点地图和该筛法可证实的范围，未验证无漏列。
9 种学校层级名称按不含冠名的通称记，14 个分部、71 个下属单位标签。学校结构信息与原目录组织 ID 同时保留。

[注册处主修代码表](https://registrar.ucla.edu/faculty-staff/courses-and-programs/major-and-minor-codes/undergraduate-majors-and-premajors)
的原 143 个 Active ID 沿用，按名称和代码同时相等连接到 140 页，其中 136 页具名课程清单。
同码未必同项目，0452 与 0453 均有多个学位或学院变体。同名未必同码，Public Health BS 就有两个注册处代码。
另 2 个原 ID 仅通过各系证据补充，总计 142 ID 分别有补充材料，137 ID 有至少两个直接课号的培养清单。
动态条件、纯荣誉或可选计算特长不单独构成具名清单。此表不添加任何分年样例计数。

| 差异 | 处理 |
|---|---|
| 0708 与原 0122 的生态学更名 | [系方新要求](https://www.eeb.ucla.edu/undergraduate/ecology-evolutionary-biology-major/)写 Fall 2026，[注册处公告](https://registrar.ucla.edu/announcements)写 Winter 2027。注册处列旧 0122 停用学季 Fall 2026。保留冲突，0708 只连系方证据。 |
| Linguistics BA 新页 051D 与原 0510 | 保留新页，原 ID 只连接[语言学系主修条件](https://linguistics.ucla.edu/undergraduate/majors-and-minors/)。不把代码差异解释为换码。 |
| Public Health BS 新页 0789 | 仅连接学院对应的 0789。原通识单位的 00J5 未匹配，不借用同名课程。 |
| Design\|Media Arts BA 0207 | 注册处列 Summer 2026 停用。保留历史树，与三项新专业分开。 |
| [Theater BA](https://www.tft.ucla.edu/programs/theater-ba/) 和 [World Arts and Cultures BA](https://www.wacd.ucla.edu/programs/undergraduate/wac) | 有单独本科页，未列在本次原 143 个 Active ID 中，不扩大原分母。 |

## 标签、课程群与版本

- 2,587 个课程组按目录容器层级与原数组位置定位，key 从 1 起逐层编号。order 为页面排序值，
  不能作为课程先后或学年顺序。另有 214 个入系政策块和 266 个专业政策块，仅保留类型、数量与条件提示。
- 11,633 次直接课程引用、4,142 个不同课程代码、4,705 个不同链接。引用中 10,085 条对应 2026，
  另有 1,428 条为 2025、118 条为 2024、2023 和 2022 各一条。27 个专业页有历史链接，其中 10 页所有课程均为旧链接。
  [Economics BA](https://catalog.registrar.ucla.edu/major/2026/ECONOMICSBA)里只有 ECON 109D、109DL 指向 2026，
  另外 23 条指向 2025。跨版对照必须另核。课号与学年版次没有对应的学生年级含义。
- `tree.select` 只处理无附加限制的固定表达。777 个有识别结果，其中 586 个局部组可展开，包括 202 个逐门列齐，
  333 个明确选取数量、51 组系列择一。系列内有其他条件、子组或动态集合时不展开。
  134 个学位页至少有一个可展开组。某些列表组合极多，`choice_count` 直接给计数，
  `alternatives` 默认拒绝超过 10,000 个结果的单组，明确传入 limit 才放大，绝不静默截断。
- 186 组标明集合，171 处有动态筛选。保留出现信息，不执行或推断筛选结果。学分字段为空或占位 0，不能据此计零学分。
  text_flags 只提示需查原文的数量、成绩、限制、学年或批准字样，可能是前置、举例或例外。
  部分未收录标题按原位置复查，空标签并不表示无标题。
- [CS BS](https://catalog.registrar.ucla.edu/major/2026/COMPUTERSCIENCEBS) 17 个准备位置和 7 个高年级具名位置共 80 种组合。
  若 capstone 取 COM SCI 152B，还需满足 130 或 132 的附加规定。40 组需要在其余位置至少选其中一门，
  已用作 capstone 的课不能再算选修。七门至少 28 学分的选修，以及科技、技术广度要求另存。
- 经济学 6 个准备位置及 6 个高年级位置共 4 种标签组合。选 ECON 104 必须保留 104L 配对，另一组为 109D 与 109DL，
  另 6 门高年级选修未展开。入学窗口、重修、成绩、实验必选条件及选修冲突分开记录。
  生态学按系方下级课程规则得到 24 种常规组合，转学生按学期制社区学院抵免的例外单列，未套用于全部学生。

## 使用与复核

```python
from university.catalogs.pathways.westwood import records, rules, tree

cs = next(p for p in records.catalog() if p["slug"] == "COMPUTERSCIENCEBS")
options = list(rules.cs_choices(cs))
edges = list(records.courses(cs))
for group in tree.walk(cs["root"]):
    if tree.choice_count(group) is not None:
        print(group["key"], tree.choice_count(group))
```

`records.programs()` 按原 143 个专业查。`records.catalog()` 按本次 145 个地址查。
`records.support()` 与 `records.progress_rows()` 是累计层接口。仅依赖 Python 标准库。

```powershell
python -B -m unittest university.catalogs.pathways.westwood.test_records
python -B -m university.catalogs.pathways.westwood.records
python -B -m university.catalogs.pathways.westwood.records --name "Economics BA"
python -B -m university.catalogs.pathways.westwood.proof --fetch --out tmp/catalogs/westwood-recheck
python -B -m university.catalogs.pathways.westwood.records --from-directory tmp/catalogs/westwood-recheck --out tmp/catalogs/westwood-recheck/coverage.json
```

前两项离线复核静态发布树、字段完整性、ID、版本、示例组合与校验和，文本统一 LF。
最后两项按校方公布的地址顺序读取网页中的静态课程数据，无需账户、不执行网页脚本。
实时网页内容、时间及哈希可能变化，复核后须另立版本。也可用 `--from-local` 读取合法本机缓存，
格式为 links.xml、menu-10.xml 和按 slug 命名的 JSON，字段与 `source.page` 返回结构一致。
补充院系与更名来源只核了公开索引片段，原始字节哈希为空，异同详见 public_rules。
