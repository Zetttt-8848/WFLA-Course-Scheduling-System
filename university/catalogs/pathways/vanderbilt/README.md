# Vanderbilt 文理学院专业与培养计划

对照 [College of Arts and Science 官方专业清单](https://as.vanderbilt.edu/undergraduate-programs/majors-minors/) 的 46 个 Major 链接，全数匹配 [全校目录](../../programs/vanderbilt.edu.jsonl) 69 个主条目里的 46 个。排除 Minor 标记。学院外的条目需另行核实。本批未使用工程学院的培养图作为文理学院路径。

| 核验对象 | 数量 |
| --- | ---: |
| Major 链接去除页内锚点后，含两处跨校方主机跳转 | 40 个 URL，33 种正文哈希 |
| 本科专业 / 选定的学位、方向、版本等细分档案 | 46 / 58 |
| 有明确专业或相应板块学分量的专业 / 细分档案 | 44 / 53 |
| 同一区块至少有两个带前缀课号的专业 | 44 |
| 档案中有明确前缀的不同课号 | 874 |
| AXLE 历史年表 | 1 个专业，6 张表，48 个学期 |

[Art](https://as.vanderbilt.edu/art/major-and-minor/) 与 [Chemistry](https://as.vanderbilt.edu/chemistry/major-minor/) 的学院链接跳转至新站。分别记录目录链接和目标页。历史域名或多专业共享文章不能按下载次数计算新增专业。目录中的 National Security 去掉合作机构注记后用作短键，来源与稳定 ID 仍按原条目核验。

## 数据含义

- [programs.jsonl](data/programs.jsonl) 每行按目录 ID 组织，`h2` 为院系正文二级标题序号，从 1 开始，排除页内跳转菜单。区分物理、心理学等专业的 BA 和 BS，保留数学的四种路径、英语的三个方向，以及 BCB、气候与环境等按宣布专业时间切换的制度。所选区块以外的方向可能未编码。
- `hours` 是原文标明的数量或范围。相同上下界表示公布的单个数字，可能是最低值。分母依 `hour_scope` 而定，如生物的 BSCI 部分与化学不计入主修的 27 学分先修分开记录。未写明合计的项目不做推算。所选变体没有明确年级时保持未分年。
- `labels` 为正文提到的有前缀课号，包含例子、备选、限制及已改名课号，不能直接转为必修。在共享表格中还可能列出荣誉与辅修的项目。转成大写，Chemistry 和 Sociology 用 CHEM 和 SOC。跳过可识别的等级阈值及省前缀的续号。课程开设、学位有效性和选课资格须另查。
- [legacy.json](data/legacy.json) 另列生物、地球与环境、化学 2025 秋以前的要求。地球与环境旧网页以 2023 秋前、2023 秋后为界，恰在 2023 秋者未分类。历史网页不再增加专业总数。

## 可以用于局部测试的规则

[rules.json](data/rules.json) 与专业名及对应来源相连。嵌套课组默认每组满足一项，数学的明确序列则每行是完整的候选路线。`prerequisites` 要求预先满足，`prior_or_concurrent` 允许同学期，额外许可须来自校方。人工核对的组合仅适用于记录的片段。

1. [经济学](https://as.vanderbilt.edu/economics/major-minor/) 主修 33 学分，单独保留统计替代选项、微积分先修及选修门槛。[经济学与历史](https://as.vanderbilt.edu/history/majors-minor/) 用两系表交叉核对 45 学分与历史必修。
2. [数学](https://as.vanderbilt.edu/math/major-minor/) 区分 32、29、35、38 个数学学分的四条路线、校内修读门槛、微积分与线性代数组合、BS 三选一方向及荣誉分组。应用方向另列院外学分。
3. [公共政策](https://as.vanderbilt.edu/political-science/public-policy-studies-major/) 新制标题写 2026 秋后，正文写 2026 秋起，边界仍待确认。方法部分按原文两条清单保留。方向需跨至少两个院系，须经审核。
4. [National Security](https://as.vanderbilt.edu/political-science/national-security-major-and-minor/) 保留分析或技术、Java 或 Python 及工程方向，明确课号先修和高年级顶点课，歧义组合待复核。
5. [BCB](https://as.vanderbilt.edu/biochemistry-chemical-biology/major/) 在 2025 秋以前宣布专业的 BA 采用基础数理之外的 32 学分，2025 秋起 BS 为 40。BS 区分 13 学分基础、6 实验、15 专业内选修和 6 通用选修，实验列表同一编号 BCB 4999 出现两次，保留两条待核实。科目开课季是专业页提示，未验证实际班次。

## 按入学准备情况查询

[生物化学](https://as.vanderbilt.edu/biochemistry-chemical-biology/biochemistry-track/) 与 [化学生物学](https://as.vanderbilt.edu/biochemistry-chemical-biology/chemical-biology-track/) 各有三种通用化学、微积分 AP 起点。表内使用 [AXLE](https://as.vanderbilt.edu/resources/undergraduate/axle/)，对应 2025 秋之前入学的学院通识体系。样表未标年份，旧通识与宣布专业时间是不同维度，不能据此替代 2025 秋以后的 BS 规定。195 个学期栏内项目中 87 项有课号、100 项有学分。另有 8 条跨学年或只标年级的说明，统一放入 `unplaced`，不分配至某个学期。合修实验的总学分只计一次，缺失学分保留空值。

```python
from university.catalogs.pathways.vanderbilt import records, rules
from university.catalogs.pathways.vanderbilt.paths import ENTRY

sample = records.term_options(1, "fall", track="biochemistry", placement=ENTRY[0])
bs = records.read_json(records.RELEASE / "rules.json")[records.BCB]
pending = rules.unresolved_bcb("CHEM 3710", ["CHEM 2212"], ["BSCI 2520"], bs)
```

最后一个函数只报告已编码的 BS 先修组。返回 None 为超出核验范围，空列表仅代表该组满足。个人转学分、注册授权、课表可行性都不在结果中。

```powershell
python -B -m university.catalogs.pathways.vanderbilt.records
python -B -m unittest university.catalogs.pathways.vanderbilt.test_vanderbilt
python -B -m university.catalogs.pathways.vanderbilt.records --out tmp/catalogs/replay-vand
```

复核和测试仅需标准库，缓存重建需 lxml。可加 `--fetch` 低频补取公开资料，`--cache` 指向本地缓存。网页只在本地处理。[来源清单](data/sources.jsonl) 记录访问日期与响应 SHA-256。网页变更即停止复建并要求重新审计。仓库文本摘要按 LF 统一换行。
