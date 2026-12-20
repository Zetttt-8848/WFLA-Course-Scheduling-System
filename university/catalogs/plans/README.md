# 本科培养路径中的学年与学期

读取校方 2026–27 本科目录的公开规划表。来源清单沿用[主项目目录](../README.md)的项目 ID。每个学校以目录中的主项目条目为分母，无法读取或未发现目标表格的项目也留在结果里。[逐校统计与文件哈希](coverage.json) 可离线复核。

本版在 7 校 1,146 个项目条目中检查了 741 条，581 条含目标表格，577 条有至少一个明确的课程代码链接。课程代码出现 13,536 次，统计包含重复课程、选项、不同学期和多个备选方案。不能用这些次数估算选课人数或教学负担。

| 校方目录示例 | 目录条目 | 查到网页 | 有规划表 | 有课程代码 | 提取口径 |
|---|---:|---:|---:|---:|---|
| [UIUC](https://catalog.illinois.edu/undergraduate/engineering/computer-science-bs/) | 194 | 1 | 1 | 1 | 单个 Computer Science BS 示例 |
| [NYU](https://bulletins.nyu.edu/undergraduate/arts-science/programs/computer-science-ba/) | 175 | 175 | 175 | 174 | 按原学期编号 |
| [UW–Madison](https://guide.wisc.edu/undergraduate/letters-science/computer-sciences/computer-sciences-ba/) | 223 | 223 | 205 | 203 | 学年和学期并列 |
| [Penn](https://catalog.upenn.edu/undergraduate/programs/computer-science-bas/) | 212 | 1 | 1 | 1 | 单个 Computer Science BAS 示例 |
| [UF](https://catalog.ufl.edu/UGRD/colleges-schools/UGLAS/CSC_BS_UFO/) | 160 | 160 | 112 | 111 | 学期序号，保留夏季 |
| [UNC](https://catalog.unc.edu/undergraduate/programs-study/computer-science-major-ba/) | 96 | 96 | 42 | 42 | 按原表的年度或学期 |
| [UC Irvine](https://catalogue.uci.edu/donaldbrenschoolofinformationandcomputersciences/departmentofcomputerscience/computerscience_bs/) | 86 | 85 | 45 | 45 | 多为秋冬春三列 |

NYU、UW–Madison、UF、UNC 和 UCI 按主目录链接核对。UCI 的 [Global Middle East Studies](https://catalogue.uci.edu/interdisciplinarystudies/globalmiddleeaststudies_ba/) 链接在采集时返回 404。Illinois 与 Penn 的批量读取请求得到 HTTP 202 空响应，范围缩至先前成功读取的公开 Computer Science 页面，其他项目保留未知。单个页面可有多张表，同一专业的多个方向不可直接相加。Illinois 的计算机科学示例中每学期单独成表。

## 读表规则

- 行键 `program_id` 连接 [programs](../programs/) 中的学位、专业、方向和单位。逐行保存 `school_id`、`url`、`accessed`、`sha256` 和 `status`。每个分片的哈希基于 LF 换行，页面哈希基于采集时的原始字节。
- `not_observed` 表示没有该条目可用的页面证据，`no_matching_table` 表示读取到页面但未发现 `table.sc_plangrid`，`plan_grid` 表示找到至少一张规划表。其他表格、PDF、独立学院网站和正文仍可能有培养要求。
- `plans` 按原页顺序记录 `section` 容器、从 1 开始的表序号 `table`、校方学分单位 `unit`、总计 `total` 和 `periods`。学年 `year` 与学期 `term` 保留原有标签。并排排版按 HTML 的 colspan 定位，空白格不挤走后面学期的课程。原文只有学期序号时学年为 null，只有学年时学期为 null。夏季和超过八学期的安排也会保留。
- 每个 `cells` 元素形如 `[行, 列, 学分, 关系标记, 课程代码数组, 附注标记数组]`。行从本表第一行含表头开始，列从 1 开始按跨度计。学分以原单位字符串保存，缺失为 null，区间不取中点，变动学分标为 variable。遇到同格多门课，该单元格学分只存一次。
- 只把 `a.code` 的明确代码计入课程。one 表示一条代码，uncoded 包括未指定课程的选修栏、通识栏和未链接文字。or_marker 与 and_marker 只记录连接词，review 表示有多种解释或占位符。脚注、建议、可选、选修和通识等关键词见 flags。未保留的正文和脚注可能改变原意，排课前须查原页确认。
- 规划表提供年级顺序与学期位置的证据。未检查完整先修关系、学业资格、可替换课程集合、院系审批、转学抵免、真实学生需求、班次或招生届别。不能把规划表直接标为毕业审核规则，也不能据此宣称该专业已经参测。

## 数量复核

对每个分期块的 `subtotal` 和每张表的 `total`，在全部值可直接读为十进制数时计算 `check`。equal 表示逐项和与印刷合计相同，equal_without_optional 表示扣除明示可选行后相同。difference 表示仍有差异。unavailable 包括缺值、区间、缺少总计和变动学分。

本批次有 3,738 个分期块可直接对齐，另有 2 个扣除明示可选行后对齐，3 个差异保留，1,840 个缺少完整数字。整表合计中，501 张与各期小计之和一致，0 张保留差异，220 张缺少完整数字。

[NYU Global Public Health and Science](https://bulletins.nyu.edu/undergraduate/arts-science/programs/global-public-health-science-bs/) 第一张表的第三学期逐行共 18 学分，印刷小计 17。BIOL-UA 223 为 1 学分，校方标注 strongly recommended。本版保留这条提醒以及差异，未将其自动判为可以删除的课程。

UW–Madison 的 [Data Science BA](https://guide.wisc.edu/undergraduate/letters-science/statistics/data-science-ba/) 和 [Data Science BS](https://guide.wisc.edu/undergraduate/letters-science/statistics/data-science-bs/) 均在 Senior Spring 列出 3、3、7 学分三项，合计 13，小计栏为 14。两表原值均保留，未补造一学分课程。

## 复测与查询

在项目根目录运行以下命令。离线复核和查询只需 Python 标准库。刷新解析另需 lxml。

```powershell
python -m university.catalogs.plans.records
python -m unittest university.catalogs.plans.test_grids
python -m university.catalogs.plans.lookup --school illinois.edu --code "MATH 221"
python -m university.catalogs.plans.lookup --school nyu.edu --code "BIOL-UA 223"
```

用 `--program-id` 和主目录项目 ID 可查看单个项目所有单元格。查询无结果只表示当前快照没有匹配项。

```powershell
python -m university.catalogs.plans.collect --cache tmp/catalogs/new-plan-cache
python -m university.catalogs.plans.records --cache tmp/catalogs/new-plan-cache --out tmp/catalogs/new-plan-candidate
python -m university.catalogs.plans.records --replay --out tmp/catalogs/plan-replay
```

采集按域名限速，默认每个学校只允许一个进行中的请求，使用已有缓存断点续取。单校用 `--school` 限制范围。站点禁止、限流或返回未完成响应时会暂停该校。刷新时应使用新目录以免混用快照，独立核对年版、样本范围、表格结构和合计差异。仅在本地有全部原始页面缓存时可用 `--replay` 重现旧批次。公开仓库没有原始页面。
