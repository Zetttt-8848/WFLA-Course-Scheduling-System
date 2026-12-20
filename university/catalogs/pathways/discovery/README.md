# UC Berkeley 专业地图与学位目录

[Berkeley Discovery](https://discovery.berkeley.edu/students/major-maps) 的 Major Maps 提供按学年或按转学生学期整理的建议。它们和 [Undergraduate Catalog](https://undergraduate.catalog.berkeley.edu/programs) 中的学位要求、Plan of Study 分开保存。2026 年 12 月 20 日查阅，未确认所有页面有统一入学届别或年版。

## 按三种来源核查

| 来源 | 核对单位 | 结果与限制 |
|---|---|---|
| [招生目录](../../programs/berkeley.edu.jsonl) 与专业地图 | 109 个招生记录、104 个地图链接 | 108 个记录关联入口，Chicano Studies 未强行匹配。校方标 Coming Soon 的入口不生成时间线 |
| 从专业地图公开链接中选取的 44 个目录网址 | 同一名称可能有两个学位或两个链接 | 44 页都能追到要求页。抽样横跨文理、工程、商科和环境等领域，不能推算全校比例 |
| 目录内的 Plan of Study | 14 个标签页、16 张表 | 其中 13 个页面实际显示表格。分子与细胞生物学页没有本次可读的表。历史学只见前两年，末尾总计未知 |

地图名称直接对应 85 个页面，11 个按工程方向后缀匹配，8 个经名称复核。商科地图含 Spieker 与 Global Management 的不同轨道。化学、Robinson 项目、材料工程与商科组合都有跨学院或名称差异，保留目录中的不同标识。网址与名称匹配表示相关资料，无法单独证明院系归属、专业有效期和学生资格。专业地图间的交叉链接也可能只是推荐其他专业。

## 要求与学分

44 个课程要求页面的静态 HTML 记录 280 组、878 个规则位置。781 个 req-courses 容器没有可见成员，保留位置和明确门槛，无法由此还原可选课程清单。min_courses 和 min_credits 各自保存下限，all_sets 指向要求组。审批与自然语言例外保留为复核项。没有把空容器理解成没有必修课。

16 张示例表的 123 个学期按校方标题保留同一年级中不同学季。只比较印刷的各学期小计与表末总计。13 张两端一致、2 张有差异、1 张缺项。以两个区间分别相加下界与上界作检查，未验证各选项能否同时修读。

| 来源 | 学期小计的端点和 | 印刷总计 |
|---|---:|---:|
| [Electrical and Computer Engineering](https://undergraduate.catalog.berkeley.edu/programs/16333U/plan-of-study-6Zx64) | 115–126 | 120–131 |
| [Electrical Engineering and Computer Sciences](https://undergraduate.catalog.berkeley.edu/programs/16306U/plan-of-study-6Zx64) | 113–122 | 120–131 |

这些差异只提示需要结合脚注和学生背景再核对。未改写校方公布的数值，未据此认定培养方案不可行。历史学页面缺少总计时保留 unavailable。

## 链接和复现

[coverage.json](data/coverage.json) 列各层分母、结果与来源。links.jsonl 以既有 program_id 连接地图入口序号和目录原码。maps-*.jsonl 按校方入口原序列出链接，catalog_links 保留选取的学位网址在地图页 a[href] 中的位置。timelines 只抽取 h3 对应年级或学期、学业规划与探索专业两个主题下列表条目的课程号形态与条件词。夏季及合并学期原样保留。活动建议中的课号不能视作必须修读。

degrees-*.jsonl 记录校方目录标识、入口和各标签页的日期与原始摘要。要求行为 [位置, 短标签, 条件和下限, 空容器数, 标记]。示例格为 [行号, 列号, 单位数, 课程号线索, 标记]。行列从 1 起，含空列。计算机科学 A5201U 的表身多一列前置空格，单独校准。preceding_transfer_marker 只表示表格紧邻的前一段出现了转学生字样。无前缀续号、通用类别、备选路径和跨学期安排不自动补齐。

```sh
python -B -m university.catalogs.pathways.discovery.records
python -B -m unittest university.catalogs.pathways.discovery.test_records
```

离线核对只需 Python 标准库。重新读取需 lxml，抓取器遵循机器人公开协议及站点延时。缓存留在本地。校方后续页面变化需重新复核名称、标签与样本边界。

```sh
python -B -m university.catalogs.pathways.discovery.records --fetch --out tmp/catalogs/new-discovery
python -B -m university.catalogs.pathways.discovery.records --replay --out tmp/catalogs/check-discovery
```
