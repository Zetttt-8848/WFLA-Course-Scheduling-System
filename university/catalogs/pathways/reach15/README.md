# Undergraduate directory 15 · USC Architecture

[See a ten-minute transfer](fall.md) · [Compare three degrees](college.md) · [Read the new evidence](evidence.md) · [Semester examples](anchors.csv) · [Nine open entries](remaining.csv) · [41-campus totals](coverage.json) · [Release 14](../reach14/)

The [USC School of Architecture](https://arch.usc.edu/) publishes an [Architecture and Inventive Technologies curriculum](https://arch.usc.edu/bachelor-of-science-in-architecture-and-inventive-technologies) under an explicit 2026–27 heading. The eight semesters add up to 128 units. The school’s separate requirements section gives the same total. The optional 131-unit route is outside this check.

![USC standard sample plan with 34, 33, 36 and 25 units across the four years](semesters.svg)

One previously unlinked entry now has direct undergraduate evidence. Nine IDs remain without a credited program link, including one graduate degree left in the original denominator. The directory counts admissions IDs. It cannot determine a campus-wide feasibility rate. The older workbench and admissions explorer can still reproduce release 14.

The [school comparison](college.md) also checks the Bachelor of Architecture and the Architectural Studies BS. Across all three examples, 23 of 26 semester totals equal the listed units, one falls within an elective range and two exceed the listed units by one. The two differences remain unresolved.

## 变动与适用范围

2026 年 12 月 27 日按[上版全部缺口](../reach14/remaining.csv)逐项复查。六所学校的 10 个原始招生 ID 中，USC 新增 1 项，另有 7 项归属待核、1 项仅有索引、1 项明确为研究生学位。[逐项核对](review.jsonl)保留校方候选来源和不采纳的理由。检索索引只用于寻找线索。尚未取得可核对的本科培养依据时，原有缺口继续保留。

| 观察单位 | 有资料关联 | 具名课单 | 培养样表 | 有年级课号 | 同表四年均有课号 |
|---|---:|---:|---:|---:|---:|
| 第十四版 | 4,322 | 3,069 | 1,416 | 1,069 | 611 |
| 第十五版 | 4,323 | 3,070 | 1,416 | 1,069 | 611 |
| 核对学校数 | 41 | 35 | 35 | 35 | 35 |

- 以 4,332 个招生目录 ID 为固定分母。USC 的 207 个 ID 现在都有某种关联，可能包括旧版资料或部分规则。其他 40 所学校的原始计数、未核查字段与整校验收状态保持不变。
- [标准样表](facts.json)提供第 1 至 4 年每年两个学期的记录。用 37 条学分项分别核对 8 个学期的总数，再对照专业相关 74、通识 48 和自由选修 6 个单位的分解。专业选修下限 9 个单位不能再加一次。课号示例每学期仅选一个，以页面列出的号码及超链接相互核对。37 条学分项含选修和其他类别，不能推断为 37 门不同的必修课。
- 院系页面写明 2026–27 学年。样表与学位要求区块均显示 2024 年编辑时间，学年标题显示 2026 年编辑时间。这些时间只用于定位来源。正式学位规则以 USC Catalogue 为准。
- 学院用第一、第二学期标示顺序。沿用第十四版要求，缺少秋春等季节名称的学期序号不能计入培养样表、年级课号和同表四年三栏。故只有关联资料和具名课单各增加一项，关联但没有符合比较口径样表的 ID 从 2,906 增至 2,907。单列 `ordinal_semesters` 保留全部八学期。两门核心课在要求段含有明确的 ARCH 前缀，逐学期举例按样表保留原始编号。没有根据课程名称拼接其他年级。
- 公开学分无法说明学生真实负荷、难度、精力消耗或教学资源，也不能单独验证真实学生请求。本版没有新增学校排课成功、验证通过或采纳的记录。

## 同院三学位的学分核对

[分学期明细](ordinal_semesters.csv)和[数值分组](school_loads.json)保留 26 个学期、111 个带学分的行项目。每个分组依次是最小单位数、最大单位数、出现次数。列出的替代项仅计一次，独立脚注不增加标准路径学分。选择范围相加只给出上下界，不证明区间内的实际选课组合可行。逐学期核对保留了以下差异。

- BArch 四年级第一学期表头为 16，列项之和为 15。次学期表头为 16，选修区间给出 14 至 18 的范围。两个学期不能相互抵消。
- Architectural Studies BS 三年级第一学期表头为 15，列项之和为 14。
- Architecture and Inventive Technologies BS 的八学期逐项一致。另两个学位在第十四版已有历史资料，本次同院对照补充了可见的 2026–27 学期数据，不增加已关联招生 ID。

覆盖文件顶层的 `ordinal_semesters` 是三份公开示例的独立统计。新增目录资料中的 `added_program_editions.ordinal_semesters` 只含本次新增 ID 的 8 个学期。两者不可相加。两处一单位差异不会转为课时、空位、学生人数或被默认满足的硬约束。

## 逐课与秋季班表对照

[对照表](fall.md)把 BSA+IT 八个学期所有 21 个带院系课程链接的印刷号码逐个与[封存的 USC 秋季 ARCH 班表](../../../policies/usc-fall/ARCH_ARCH.json)核对。8 个严格吻合，13 个未精确匹配。学校印刷号 105AL 与班表 105A 不作同号处理。只比对原表可见的院系课程链接，通识课和其他院系课不在对照范围内，无法据此判断整学期可排。所有列都使用同一份秋季观察，不把第一学期推为秋季，也不把缺失推为春季开设。

每个精确命中课号各有一个可见班次。同一年级同一学期的四对命中项中，三对的每周授课日互不重合，一对在周一相隔 10 分钟。该组为 ARCH 588 和 ARCH 470A。实际授课周、地点、步行时间、审批以及名额均待核。500 号段按[注册处分类](https://arr.usc.edu/registration-services/)属于研究生课程。依据[当学年手册第 69 页](https://oec.usc.edu/wp-content/uploads/2026/08/Student-Handbook-2026-August-25-002.pdf#page=69)，本科计分需要任课教师同意、主修系主任事前批准、系里书面通知注册部门，累计 USC GPA 不得低于 2.0。代码只核对已列条件，无法授权选课。预留研究生学分的另一条规定不用于本项。

## 按来源复核

1. 从[校方本科目录](https://www.usc.edu/majors-minors/page/3/)的专业名、学位、学院和稳定 ID 出发。由[建筑学院首页](https://arch.usc.edu/)本科导航进入目标页。页面面向读者的链接仍可使用，即使站内搜索不收录这个页面。
2. [单页核对器](usc.py)只读页面中 `usc-arch-state` 的目标对象，使用与页面路径一致的键。先核对标题和区块顺序，再分别读取 `curriculum-head`、`curriculum-track`、`curriculum-footer` 和原文键名 `requirements-accordian`。页面还包含其他专业和媒体信息，均不导出。
3. 页对象校验值来自撤销 Angular 五个字符替换之后、尚未重新排列 JSON 键的精确 UTF-8 对象。另对[选取事实](facts.json)排序后紧凑编码，单独核对校验值。前者可捕获页面局部变动，后者可说明本次采用的数字和链接是否改变。只有公开事实、链接和程序随仓库分发。网页原件、图片、完整课表、校内账号及个人记录均不随仓库提供。
4. [资料关联](decisions.py)逐条比对上一版的 10 项，保留原缺口原因。[交叉核对](audit.py)从原招生清单和本次公开事实独立计算新增来源对应的 5 个指标。该核对复用了相同来源，不构成第二份独立学校证明。[目录重放](coverage.py)按 4,332 个稳定 ID 重算每校来源与缺口，并保留未知项。
5. [逐项核对表](evidence.md)中的链接均指向学校。8 项仅有搜索索引或受限于原文未能重取，1 项为院系正文但无法确认学位名称沿用，1 项为核验过页面对象的 USC 项目。外部网站更新或撤下资料时，离线事实表可复算，在线比对会提示来源变化或读取错误。

## 本地重放

从仓库根目录运行。前四条命令只用仓库中的输入。最后一条导出到尚不存在的子目录，保留原始数据。

```console
python -m unittest -v university.catalogs.pathways.reach15.test_reach15
python -m university.catalogs.pathways.reach15.coverage --deep
python -m university.catalogs.pathways.reach15.coverage --school usc.edu --metric named_list --period current --added-only
python -m university.catalogs.pathways.reach15.coverage --school cmu.edu --reviewed-only
python -m university.catalogs.pathways.reach15.coverage --bundle release15-replay
```

只需校验事实文件时，运行 `python -m university.catalogs.pathways.reach15.usc`。如需比对本人合法持有的未修改 HTML 响应，添加 `--html path/to/page.html`。明确添加 `--online` 才会读取一次固定的公开 USC 项目网址。不会跟随跳转、打开课程或媒体子链接、上传本地材料或写入网页。页面改版后请先检查差异，保留原版以供复现。

运行 `python -m university.catalogs.pathways.reach15.ordinal` 可单独复核三专业的离线统计。如果明确添加 `--online`，将各读取一次三个公开项目页。可用 `--degree BArch`、`--degree BSAS` 或 `--degree BSA+IT` 限定一个学位。需要比对本地保存的页面时，使用 `--degree BArch --html path/to/page.html` 等参数。
