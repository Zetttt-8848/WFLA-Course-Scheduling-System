# 41 所大学的本科排课资料与获取条件

[下载可筛选 Excel](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/university/provenance/campus-sources.xlsx)。七张工作表对应逐校核对、权限与资料范围、教学样例、场地、缺口、IPEDS 报告期和数据字典。空白的正式验收列表示没有核实到实测值。公开版逐单元与生成结果比对，生成时间会随本地重建变化。

[逐校统计表和校方链接](SCHOOL_INDEX.md) · [逐条中文核对记录](sources.json) · [正式验收规则](../campus/preregistration.json)

**本批结论为尚无法验证。** 2026 年 12 月 27 日查阅的 93 个校内页面中，未取得能将真实逐生需求、教学资格、席位和可用资源连接起来的完整校园数据包。各校的 N、K、硬冲突数和是否通过 95% 均留空。资料检索未覆盖所有校内系统，无法据此推断学校内部是否有相应记录。

## 研究章程

本次做描述性核查，目标是找出能实际用于全校复核的公开输入，并说明其边界。按校方域名关联 [项目冻结名单](../baseline/ranking.json)。采用 2027 年版 National Universities 的前 40 名门槛，8 校并列第 34，下一名为 42，共 41 校。沿用项目既有名次核对结果，榜单主站完整名单尚未直接核验。

观察单位为学校、目标学期及校方页面。学期目标为 2026 年秋季本科课程。每所学校分别核查四个问题。

1. 可否取得逐生、选课前冻结的完整请求及合法使用依据？
2. 课表入口能核实哪些教学班、授课地点和注册状态？
3. 现有师生与房间证据的时间、统计对象和可调度资源如何区分？
4. 能否对同校同学期完整本科人群运行统一的资格、排课和事件校验？

## 来源层级

首选校方注册处、校务研究部门、数据治理政策与正式课表。其次使用学院示例和校内服务机构说明，只保留其陈述范围。查阅正文及相关段落后记录标题、链接、定位、口径、标注日期和核对日。检索摘要和无法访问的正文未单独作为依据。

师生统计、班次样例和房间记录来自已版本化的 [IPEDS 提取](../census/README.md)、[规则档案](../policies/) 与 [教室记录](../policies/offerings.py)。本轮重算这些文件中的汇总与关联，未重新采集所有外部原表。页面核对不构成独立第三方鉴证。

## 核对记录

93 个页面按 URL 去重，其中 48 个涉及学生资料，45 个涉及课表。每校两类均有记录。页面数量不衡量学校开放程度。少数页面由同一机构维护，不能视为独立样本。

| 公开观察 | 能确定的内容 | 仍缺的证据 |
| --- | --- | --- |
| [MIT Class Lists](https://registrar.mit.edu/classes-grades-evaluations/class-lists) | 按职责列预登记与注册名单 | 全部有效意向、替代选择和未获满足者的获准联接 |
| [WashU 学生资料权限](https://data.wustl.edu/student-data-program/student-data-request-process/) | 主管和注册处审批，涉及候补使用情况 | 候补以外的完整需求、独立人数和实际分配 |
| [Wisconsin 资料申请](https://registrar.wisc.edu/datareports/) | 说明校外申请入口 | 未发出申请，未获任何数据授权 |
| [Cornell 学生数据使用](https://registrar.cornell.edu/about/use-student-data) 与 [BU 申请范围](https://www.bu.edu/reg/faculty-staff/data-requests/) | 学生或校外项目申请有明显限制 | 不能据此假定匿名逐生数据可获得 |
| [UVA 地点说明](https://hooslist.virginia.edu/FAQ) | 公开视图隐藏楼宇和房间 | 完整资源冲突复核需要可核验地点与时窗 |
| [U-M 班次目录](https://ro.umich.edu/calendars/schedule-classes) | 当期有全部与开放班次两组链接 | 2026 秋四个链接在本次匿名读取时转向登录页。未读取后续页面 |

U-M 的核对仅指链接当时的匿名响应。[全部 CSV](https://ro.umich.edu/system/files/timesched/pdf/FA2026.csv)、[开放 CSV](https://ro.umich.edu/system/files/timesched/pdf/FA2026_open.csv)、[全部 PDF](https://ro.umich.edu/system/files/timesched/pdf/FA2026.pdf) 和 [开放 PDF](https://ro.umich.edu/system/files/timesched/pdf/FA2026_open.pdf) 的目标均为学校登录端点。未来访问行为可能改变。公开说明里也有历史政策，尤其 Stanford 和 Dartmouth 的早期文件，应在使用前复查适用版本。

## 范围筛查

[IPEDS](https://nces.ed.gov/ipeds/datacenter/DataFiles.aspx?year=2024&surveyNumber=-1) 为 2024–25 暂定发布版。本科头数使用 2024 秋季报告期，教学人员头数与全时当量使用 2024 年 11 月口径，均按报告单位列出。校本部、异地、医学教学和研究生教学不能直接合并为本科供应。报告城市只作定位。纽约大学 Tandon 的内部报表仅代表该学院，未推及纽约大学其他校区。Dartmouth 的单课页面不外推全校。

前期规则档案共有 104 条教学时间样例。教室文件有 2,169 条记录，其中 2,151 条标有容量，18 条未标容量。行数不是独立教室数。字段来自不同年份和用途。未计算全校课表覆盖百分比，未把容量相加为选课上限。

## 对象筛查

学生记录渠道在 `channel` 中标为 `policy`（规则说明）、`role`（按职责访问）、`research`（研究申请条件）、`request`（一般请求）、`external`（明确提及外部请求）或 `restricted`（明确限制特定请求）。该分类只表示对应段落的主题。多种条件可能同时存在。

课表渠道包括 `guide`（说明或流程）、`public`（可查阅的入口）和 `sample`（局部示例）。公开入口可能要求登录后才能访问具体资源。`method` 的 `official_text` 表示查阅校方正文的相应部分，`official_html` 表示直接读取校方匿名页面，`official_text_and_links` 表示附加检测校方链接响应。无资料申请、登录、联系工作人员或接收个人记录。校方页面的访问须知与本项目数据使用授权分别记录。

选课成功记录排除了未注册者，不能反推原始请求。购物车也可能含可替代的选择。房间标签未提供其他时段的占用情况，教师姓名未提供教学资格或工作量。即使汇总人数相同，选课请求之间的重叠分布仍无法从边际人数唯一还原。

## 结论与复现

此表只核查资料。41 校各有 12 类完整性证据未在本批建立，共 492 个待核对项目。每校 22 个场景共 902 个应验收单元，不能将这些未运行的单元记作失败或成功。

在仓库根目录执行以下命令。前两条只依赖项目离线输入和标准库，导出 Excel 另需项目的 openpyxl 依赖。

```sh
python -m university.provenance --check
python -m unittest university.provenance.test_registry
python -m university.provenance --out output/dec27/provenance/01
```

输出含七张可筛选工作表及 `registry.json`、`dictionary.json`、`progress.json`。学校行按域名连接，房间和教学样例的来源键要与学校、资料类型一并使用。字段为空表示未提供或未测。进度仅登记为 `real_partial / reference_only`。校验对比规范化报告摘要及逐校表，不能证明网页至今未变。核实上游版本有意改变后才用 `--refresh` 重建索引。

## 后续和风险

新公开资料若提供同学期请求时序、候补与拒绝等真实计数，应先核查时间、单位、统计范围、申报资格和跨班去重，再与逐生需求及排课资源分开审计。若将来获得合法的匿名完整输入，应在授权范围内使用[本地交换模块](../exchange/)，保持原始分母和全部硬约束，另行执行正式校验。

## 补充交叉核对

- [2027 年名单](rank_audit/README.md)保留 41 校和下一个名次的两所学校。三份汇总表按校名核对，另有 23 个公告、校报和新闻来源。发布方全榜仍不能直接核实。
- [MIT 2014 年试点](mit_pilot/README.md)按不同统计人群复核，不把收到邀请写成选课成功。
- [Berkeley 2027 年春季经济系](berkeley_linkage/README.md)把总数、单门课和联选限制依次收紧。材料只提供推导汇总，逐班明细没有公开转载。该学期已查阅，不能再作未接触的确认样本。
- [Davis 与 Carnegie Mellon 的搬迁公告](relocations/README.md)核对上课地点、时钟和房间交替。事件日期、受影响课程数和新场地均有明确口径。公告时间不能代替当事人完整复课时间。

## 学校发生过哪些排课中断

[17 起事件和 44 项观测](disruptions/README.md)保留原始单位，分列校方计划、撤回和确认。[逐间换房公告](relocations/README.md)可以重建教室变更，不能复原每位学生的其他课程及通勤。[Brown 的 2026 秋时段与例外](brown_blocks/README.md)从原始存档和校方原文重算时段匹配，区分 2 间明确点名、8 间根据房号目录推定、秋季继续关闭的计划。正好预计 40 人的 U 时段、真实会议冲突和房间使用权都保留待核。

[补充学校记录](continuity/README.md)逐项保存其余 25 所学校 34 条校方链接、28 个条目和 90 项观测。Johns Hopkins 与 UNC 的两项只能说明研究范围。Dartmouth 开课数及 Boston University 调查交集的反推各有条件，未写入实测指标。三组材料合计覆盖 41 所学校，尚无一个能从中复原受损学生名单和同一批人的修复结果。

## 匿名登记资料

[Cornell Fall 2019](cornell_enrollment/README.md)为公开匿名登记资料，14,811 人这一组包含本科与学士前继续教育。登记课表和选课前愿望不同，档案没有课堂时间、师资、选课资格、未满足请求和可用席位。核对时保留本科课与其他层次共用的 1,062 个教学节点。只存不可逆向读回个人关系的统计与来源摘要，不在仓库中分发逐生数据。
