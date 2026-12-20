# 本科目录与方向页的逐项对应

2026 年 12 月 20 日查阅三所学校的 606 个公开页面。页面中的专业路径、方向、建议修课表分别计数。下表的“已链接”按既有目录的 program_id 去重。“有年级表”要求链接到至少一张由学校标明年级和学期的表，允许部分格子只写选修类别。

| 官方入口 | 目录项目 | 已链接 | 有课程号表 | 有年级表 | 公开 URL 数 | 课程列表 | 年级表 | 年级学期列 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Carnegie Mellon](https://coursecatalog.web.cmu.edu/schools-colleges/) | 75 | 58 | 54 | 17 | 108 | 913 | 68 | 239 |
| [Georgia Tech](https://catalog.gatech.edu/programs/) | 43 | 42 | 42 | 0 | 233 | 236 | 0 | 0 |
| [UT Austin](https://catalog.utexas.edu/undergraduate/programs/) | 144 | 141 | 141 | 140 | 265 | 635 | 263 | 2,199 |

- CMU 的 2026–27 目录中有 73 个带学士学位缩写的链接、17 个 Additional Major 链接、18 个方向或方向入口。Additional Major 需要按校方规则附加修读。仅按科目名称做联结，保留 14 个未对应链接。18 个方向只保留目录路径。navigation 存校方网页上级链接，含院系和跨学院项目。目录位置不足以证明行政隶属、授予权或个人资格。26 个页面呈现 68 张表，同一套路径可能按前两年与后两年分表，多院系重复发布也会分别保留。课程号里的斜杠保留原样，18-2xx 一类通配条件另存。计划表未给出对应的分项学分列。
- Georgia Tech 的 2026–27 学士目录有 42 页，进入这些页面再取 229 个站内项目链接，按网址合并为 191 页。部分计算机方向对在不同顺序下指向同一网址，via 保留所有原次序与标签。方向页沿用父专业的目录标识，仅表示链接关系。原学位目录多出的 Computer Engineering (Dual BS) 保持未匹配。未观察到同类年级网格，课程编号不用于推断学生年级。
- UT Austin 的网站为 2026–27 版，[本科目录](https://catalog.utexas.edu/undergraduate/) 标为 2026–28。A–Z 入口按学士学位缩写筛选，保留含本科阶段的联合及本硕项目。以学位、完整名称或最长明确父专业名称对应，10 条写法差异见 [directory.py](directory.py) 的 UT_REVIEWED。4 个路径页各对应两个目录标识。3 项集成学位尚未匹配。第 3 学期不自动当作暑期，学年最长到第 6 年。262 页共 263 张表，3 个宗教学路径仅记录课程清单。

## 复核结果

UT 的 2,199 个学期中，2,034 个可将各格学时直接相加核对，其余 165 个含空白等情形，标为 unavailable。263 张表的学期小计相加都等于表内总计。再独立与页面二级标题中的总学时比较，261 张一致、1 张缺少可识别的标题、1 张不同。[营养学本硕项目](https://catalog.utexas.edu/undergraduate/programs/nutrition-integrated-coordinated-program-dietetics-bsntr/) 的标题列 150，示例表内为 152，保留两项原值。示例与要求可采用不同口径，此处没有推定错误或修改毕业门槛。

三校共记录 31,470 次课程列表中的课号、5,703 次年级表中的课号。每张表在各自 URL 内计数，同一课程可能多次出现。显式 orclass 或受限菜单提供 2,397 组结构清楚的并列备选、242 组可识别数量的缩进菜单。脚注、学分、选课资格和跨组选项兼容性仍需复核。另有 313 组保留结构但不作简单选择题处理。

## 读取与复现

每校 coverage.json 给出来源入口、日期、校历版本、过滤口径、分类数字及各分片 SHA-256。原始 HTML 摘要对传输后的正文计算，仓库文本摘要将 CRLF 还原为 LF。pages-*.jsonl 每行是一页，含原链接、观察日期、出处、课程结构和校验。links.jsonl 每行一个 [既有目录](../../README.md) 的项目编号，保留空列表。原始链接位次从 1 开始，at 对应目录选择器，via 对应父页面中的项目选择器。无特定入学届别与开课学期证据时对应值为 null。

课程表行及组采用 [课程要求表](../../requirements/leaf/README.md) 的格式，行含原行号、类型、关系、课号数组、学分文字、标记和数量。计划格为 [行号, 列号, 学时, 关系, 课号数组, 标记]，行列从 1 开始。CMU 表按顶部年份列跨度对齐第二行学期名。不同课程号连写或存在通配时保守标记 review。上下文段落仅收集识别出的课号、条件标记和数值。数据不足以推导个人课程资格、完整培养路径或实际开课。

从仓库根目录离线复核，只需 Python 标准库。

```sh
python -B -m university.catalogs.pathways.branches.records
python -B -m unittest university.catalogs.pathways.branches.test_records
```

重新提取需要 lxml，CMU 使用 certifi 提供的 CA 验证 TLS。先读 robots，每主机单线程，按站点限速。缓存留在 tmp/catalogs/pathways 下，输出必须是未使用的目录。新日期或页面改版可能产生不同结果。用同批本地缓存加 --replay 逐页比对发布版。

```sh
python -B -m university.catalogs.pathways.branches.records --fetch --out tmp/catalogs/new-branches
python -B -m university.catalogs.pathways.branches.records --replay --out tmp/catalogs/check-branches
```
