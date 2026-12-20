# Illinois Grainger 本科学期图

[本科咨询目录](https://advising.grainger.illinois.edu/degree-programs/curriculum-maps)的 22 个标题下有 34 条入口。28 条指向 Grainger 主站学期表。Synthetic Biological Engineering 的地址缺失路径，在[同专业其他方向的目录](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/abe-beib-fa2024)找到[对应图](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/abe-sbe-fa2024)。其余 5 条位于其他站点，本次只保留目录指向。这五条是 Chemical Engineering + Data Science、CS + Bioengineering、CS + Physics、ILEE 与 Materials Science & Engineering + Data Science。

| 范围 | 路径 | 学期 | 格 | 含课号格 |
|---|---:|---:|---:|---:|
| 目录对应 | 29 | 232 | 1,236 | 887 |
| 增补历史图 | 21 | 168 | 908 | 559 |
| 合计 | 50 | 400 | 2,144 | 1,446 |

本地本科主目录有 194 项，Grainger 对应 BS 有 23 项，目录图按名称及 4 条别名关联 17 项。其中 16 项至少一张图的四个学年都有明确课号。Physics 缺少年级连续课号。路径、页面、方向与专业 ID 分开计数，合计含历史的 266 个不同课号跨年不可直接合成同一学期的需求。课程图只支持培养方案分析。没有席位、上课时间、实际选课人数或学生身份。

## 年份与冲突

- 2026-12-20 采集。53 份 HTML 的日期和原始字节摘要在 [sources.jsonl](data/sources.jsonl)，目录位置见 [index.jsonl](data/index.jsonl)。[maps.jsonl](data/maps.jsonl) 的 url 指向原始图，via 指向来源页。历史图由目录图本身的 Academic Catalog year 链接识别。仅在明确标记的范围内解释适用届别，不能凭链接仍然在线推断 2026 级适用。
- 29 张图中 22 张年份标记相符，4 张未找到年份，3 张标记冲突。14 个专业至少有一张年份相符的目录图。材料方向两份标为 2023–24 的图也有 2022–23 标题，保留所有定位字段。年份相符只比较显式年份，不验证其他条件。
- [Physics 图](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/physics-map)标题 2025，表注 2022，选修列表链向 Engineering Physics。[系所 BS in Physics 页](https://physics.illinois.edu/academics/undergraduates/physics)同时指向 Physics BS 目录项与[系所图](https://physics.illinois.edu/academics/undergraduates/curriculum-map)。两张表 41 格的学期、课号与占位、学分、先修共修字段全部一致，故关联 Physics BS，保留年份冲突。两份历史 Physics 方向不强行链接当前 ID。
- [CS 图](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/cs-map)列 CS 124，[2021 年秋以前的图](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/cs-map-before-fa2021)列 CS 125，未将二者自动视为等价课。

## 字段及排课接口

按 courseTable 的 semester 表头和 data-semester 读取学年学期，单格定位键为 path_id、year、season、items 中的序号。同一图可有多格同名选修，材料图还有重复的 MSE404。code 取 data-label，category 取匿名选修类名。credit 为该格 data-credits-min 和 max，含真实 0 与 3.5。display_sum 只是所示格子的列和，包括可选课，未扣除可重合要求。签名使用 LF 换行。

pre 和 co 分别按 data-pre、data-co 保留 token 及重复。edge_groups 按图例将每一格内不重复的 token 分为仅先修、仅共修、重合的已获学分或同步修读。2,473 个引用中 813 个未在同图出现，可能含其他入口课、占位或拼写问题，保留原值。引用不编码 AND、OR 或完整资格逻辑，不应直接生成硬约束。notes.n 对应有 data-target 的第 n 个列表项，targets 按竖线切分。16 项存在目标不符或缺失，保留 unmatched 标记。bundles 表示经检查的可替换示例，内层同时修读、外层择一，minor_context、转学生与可选标识需分别处理，mentioned 只供核对。其它文字条件不在此提取范围。

[机械工程图](https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/mechanical-map)注 3、10 给出奇偶分流。mechanical_variant 使用两个抽象组，无需任何编号。奇数组一年级交换 RHET 105 与 ME 170，偶数组四年级交换 ME 470 与一个匿名技术选修格。假定一年级秋春二选一时采用互补安排，未纳入替代写作课。重算学分列和并且保留课程总量。[该页所链静态 PDF](https://ws.engr.illinois.edu/sitemanager/getfile.asp?id=3962)第 1 页顶行的学分范围由人工核对，页脚修订标记 3/22。与 HTML 格子列和比较，8 列范围均有交集，1、2、7 列范围不完全相等。PDF 的分流与替换说明提示需要逐项解释，未按 PDF 改写 HTML。

~~~python
from university.catalogs.pathways.grainger.records import term_options, edge_groups, mechanical_variant

# Each result is one path. Keep all items and their source. Do not pool alternate paths.
for t in term_options(1, "fall"):
    if t["path_id"] == "cs-map":
        print(t["edition"], [(i.get("code"), edge_groups(i)) for i in t["items"]])
print(mechanical_variant("odd")["terms"][0]["variant_sum"])
~~~

按学校、版本、专业和路径先选择样表，再逐门匹配有相同学期证据的班号。代码后缀、实验讨论组合、限选条件与占位课仍需独立核验。默认不读历史版，传 historical=True 才包含历史数据。

## 离线验收与复取

~~~console
python -B -m university.catalogs.pathways.grainger.records
python -B -m unittest university.catalogs.pathways.grainger.test_grainger
python -B -m university.catalogs.pathways.grainger.records --fetch --cache tmp/catalogs/illinois --out tmp/catalogs/illinois-release
~~~

默认读取已发布结构化事实并验证文件指纹、目录链接与计数。复取需 lxml 与空输出目录，逐站遵守公开访问规则，原页面只进入本地缓存。已有缓存可省略 --fetch。可用 --check-pdf 加本地 PDF 路径核对上文的独立校样。新版网页内容变化会触发复审。
