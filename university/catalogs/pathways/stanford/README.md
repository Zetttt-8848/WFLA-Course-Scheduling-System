# Stanford 本科学位与方向要求

对照 [Stanford Bulletin](https://bulletin.stanford.edu/) 与 [原目录的 67 条本科主记录](../../programs/stanford.edu.jsonl)，沿用同一批页面、校方链接和原文摘要。查阅日期见每页 accessed。各页没有统一可核定的入学届别，保留 term 与 entry_cohort 为空。

## 怎样读这些数

67 个项目页都给出了项目最低单位数和全校学位最低单位数。例如 [计算机科学](https://bulletin.stanford.edu/programs/undergraduate/computer-science/bachelor-of-science) 分别为 93 和 180，两个数不可相加。25 页有 Subplans 栏目，合计 125 个顶层方向位置，117 个不同标题。不同主修可以出现同一方向名称。计算机科学页列出 10 个方向，未按名称把它们拆成独立学位。

- 2,654 个展开区按 Requirements、Subplans 和 Honors 分开，保留原有父子关系。有 1,496 个课程选择列表和 5 个项目选择列表。课程列表中有 719 项标明数量门槛，其中 604 项给出门数，125 项给出单位数，10 项同时给出两种门槛。
- 18,885 次具名课程出现位置对应 5,396 个不同课号。固定单位数 13,378 次，范围单位数 5,492 次，缺值 15 次。Comparative Literature 第 10 个列表含一个校方占位链接，存为 null 并另计，未纳入课号次数。issues.no_units 也包含这个占位，故为 16。
- 页面要求、方向和荣誉项目的课号可能重复，相同课号不同场景也可出现不同单位数。没有从课号反推年级，未纳入正文 417 个额外课程链接。资格、先修、通识与审批文字必须回到原页复查。以上数据不构成完整的毕业要求、可选课清单或实际开课记录。

## 文件和定位

[coverage.json](data/coverage.json) 记录观测口径和按 LF 规范化的文件摘要。每个 pages-*.jsonl 文件按项目分行。通过 program_id 关联原目录，source_id 关联 [来源](../../sources.json)。

- section 是 article 内 role=region 展开区按文档顺序从 1 起的编号，parent 关联最近上一级，name 只保留一级栏目或方向。subrule 为上层明确的 all、any 或 min 及阈值。没有此字段时不推断组合方式。标题标记和未解析正文仅作线索。
- list 是本页从 1 起的选择列表位置。selector 单独保存门数 courses 与单位数 units 的上下界，null 上界表示仅见下限。any 沿用原义，未改写成精确一门。enroll_any 与完成课程的要求分开。type=program 表示其他项目，不能当作课程。
- children 依次为 [关系, 成员数组]。成员保存 [课号或项目号, 单位数区间]。351 个 or、81 个 all 均来自校方显式连接箭头。60 个多课程 pool 缺少显式连接，不推断全选或任选。课号均与 /course/ 链接逐一核对。

## 离线检查

```sh
python -B -m university.catalogs.pathways.stanford.records
python -B -m unittest university.catalogs.pathways.stanford.test_records
```

持有与 [目录采集工具](../../README.md) 同批的本地 HTML 时可安装 lxml 后复算。来源指纹不同会中止，避免把新项目内容接到旧快照。

```sh
python -B -m university.catalogs.pathways.stanford.records --cache tmp/catalogs/cache --out tmp/catalogs/check-stanford
```
