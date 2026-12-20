# 两所学校的 2026 年秋季公开开课事实

本快照只支持局部事实核查。Cornell 是留出校，本模块没有调参或运行排课实验。Columbia College 的院系公报涵盖部分跨院课程，不能代表整个 Columbia University。两校均未提供本项目需要的逐人申请、资格、保留席位和教师可用时段。真实全校本科获配率尚无法验证。

## 观测范围

| 2026-12-20 UTC 抽取 | Cornell | Columbia College |
|---|---:|---:|
| 本期索引范围 | 176 个公开科目 | 59 个院系或项目链接 |
| 去重课程代码 | 4,442 | 1,026 |
| 去重班号 | 9,866 | 1,972 |
| 逐次时段行 | 10,773 | 1,998 |
| 星期与起止时刻齐全 | 7,924 | 1,662 |
| 同时有逐行日期区间 | 7,924 | 0 |
| 全部时段已知的班号 | 7,023 | 1,636 |
| 固定时段且可定位到具体房间 | 0 | 1,477 |
| 其中可与本项目已核实教室记录对应 | 0 | 12 |
| 官方字段明确含本科受众的班号 | 6,287 | 1,664 |
| 公布 Enrollment 分母的班号 | 0 | 1,972 |

“逐次时段行”是校方给出的 meeting 行，一行可以覆盖多周。未知时间仍占一条记录，不能视为自由安排。课程代码、班号、组合组别、教室与不重复学生各有不同的计数单位。不能把两个同一实体教室里的班号直接当作两个独立资源池。

## 查看与复算

从仓库根目录运行。读取与测试不访问网络。采集 Columbia 页面以及相应的 HTML 解析测试需要 beautifulsoup4。

```bash
python -m university.policies.rosters
python -m pytest university/policies/test_rosters.py -q
```

```python
from university.policies.rosters import meetings, metadata, page_totals

rows = (r for r in meetings("cornell.edu")
        if r["career"] == "UG" and r["campus"] == "MAIN" and r["location"] == "ITH")
print(sum(1 for r in rows if r["clock_status"] == "fixed"))
print(metadata("columbia.edu")["sources"]["mathematics"])
print(list(page_totals())[:1])
```

`rosters/<学校域名>/index.json` 给出列名顺序、学校与学期、版本、各源 URL、UTC 读取时间、响应 SHA-256、索引记录数及分片摘要。分片是 UTF-8 JSONL 数组，不含授课者字段、联系信息、课程描述或逐班人数。读取时验证每个分片的记录数、摘要与列长度。Windows 检出换行符统一还原为 LF 后再核对摘要。原始网页、API 响应与说明文本不随仓库发布。

通用字段包括 `subject/course/ref/section/index`、`days/start/end`、`clock_status`、`first/last/date_basis`、`building/room`、`section_credits` 和 `source_key`。本地时间采用 24 小时制，周一到周日为 MTWRFSU。空值仅说明本次提取没有可靠证据。查找一门课要按学校、学期和完整课程代码，查班还需使用 `ref`，不可仅按 001 等短节号。多条时间行须一起处理。读取器另附来源、版本、受众代码、地点键和库存键。

### Cornell

[Class Roster API 说明](https://classes.cornell.edu/content/FA26/api-details) 与 [FA26 科目索引](https://classes.cornell.edu/api/2.0/config/subjects.json?roster=FA26) 限定检索范围。用 [官方 acadCareers 配置](https://classes.cornell.edu/api/2.0/config/acadCareers.json?roster=FA26) 识别 UG。不能由课程号判断学生资格。6,287 个 UG 班号中有 6,207 个同时满足 MAIN 和 ITH。只筛 MAIN 会包含异地课程。其余地点的日历和通勤需另核。

- [CS 1110 样例](https://classes.cornell.edu/browse/roster/FA26/class/CS/1110) 所属科目的 [API](https://classes.cornell.edu/api/2.0/search/classes.json?roster=FA26&subject=CS) 分为 course、enrollGroups、classSections 与 meetings 四层。保留 `course_id/offer_number/academic_group/career`、学分上下界 `min_units/max_units`，以及 `type/graded/mode/consent/status_code` 原码。计入课程要求的学分和学生实际能否选课需单独查证。
- 7,326 个 `group_id` 是该版本内的课程代码加原始 enrollGroups 顺序。保留 `required/optional` 类型和 `combinations` 中的对方代码与关系码。不能由此断定任意 lecture 与 discussion 可自由组合，不能按相同时间推断共享容量。授权、限制和联选都要先核对。课程和选课说明只保留字段是否存在的标记。
- `first/last` 严格来自 meeting 自身，另留 `section_first/section_last`、`session_first/session_last`、`part_of_term`。例如 CS 1110 的 17236 号班 meeting 截止 12 月 7 日，班与 session 记录截止 12 月 19 日。不能把考试期一并补成授课。原始 Su 归一为 U。无时刻的会议保留未知，有些课程的授课形式码另有意义。
- 公开状态是读取时的标记，非当时学生有权进入的证明。本 API 没有具体教学房间或公开的班级人数上限。

### Columbia College

来自 [Departments of Instruction](https://bulletin.columbia.edu/columbia-college/departments-instruction/) 的 59 个院系和项目页，另一个搜索导航链接已排除。只读 Fall 2026 对应表段。原表可能在同一张表继续列出 Spring 2027。50 个页面贡献至少一行主来源，其余页面为零行或与其他项目重复。重复项按 call number 加时段与地点去重并保留 `alternate_sources`。同一 call number 不同时段全部保留。

- [官方课程前缀表](https://bulletin.columbia.edu/general-studies/courses/key-to-course-listings/) 明确 UN 指本科，GU 指本科与研究生。这里有 1,425 个 UN 班号和 239 个 GU 班号。W、E、BC、CC 等其他代码照录，未折算为全体本科生可选。公报没有逐班日期，不能从全校校历给这些记录补值。
- [公开课程表](https://bulletin.columbia.edu/columbia-college/departments-instruction/computer-science/) 的 Enrollment 字段按 N/M 列示。逐班只保留 `enrollment_denominator` 即 M。它可用于核对公开分母。有些[单班目录](https://doc.sis.columbia.edu/subj/PHED/C1001-20263-404/) 另列 max、Open To、Approvals Required 等。公报分母本身不能说明可用席位、留给哪个学生群体、是否合班，亦不能代替房间容量。不同 call number 仍可能共享资源。
- `page_totals()` 的汇总以目录路径排序，按首次出现的 call number 归属到互斥页面。每页至少 10 个有 N/M 的不同班号且 N 合计至少 10 才保留。多时段重复只算一次，同页数值矛盾时不纳入。44 个达标页面覆盖 1,953 个不同班号，汇总 N 为 44,926，M 为 66,403。两数是表格字段合计，不能解读为不同学生数、真实需求、物理席位总数或获配率。来源链接和抓取日期随页面汇总返回。未记录逐班 N，尤其不要试图反推小组数据。
- 教室字段只收明确房间号，排除楼层、TBA 等占位。唯一名称映射是 [Pupin Laboratories 428](https://registrar.columbia.edu/content/pupin-laboratories-information-and-photos) 对应已核库存的 Pupin 428。体育项目中含歧义的 Sa S 组合以 `ambiguous_days` 标记，不能据此排出无冲突结论。

## 重新采集到新目录

仅在需要新版本时联网，按学校公开接口和页面的适用条件使用。Cornell 请求间隔大于一秒，遇到拒绝或限速即停。缓存只保存脱敏时间、字段标记、代码、来源和经过阈值处理的汇总。给同一次中断的采集使用原缓存路径可接续。新观测应启用全新缓存，避免跨日混用。下列示例的日期需改成实际快照日期，程序拒绝覆盖已有导出。

```bash
python -m university.policies.cornell tmp/new-cornell
python -m university.policies.columbia tmp/new-columbia
python -m university.policies.extract_rosters cornell.edu --cache tmp/new-cornell --dest tmp/new-rosters --version 2026-12-20
python -m university.policies.extract_rosters columbia.edu --cache tmp/new-columbia --dest tmp/new-rosters --version 2026-12-20
```

后续变更可能改变页面、科目索引与原始摘要。应在新快照独立核查源结构与缺失项，不能用新的公开记录覆盖原有实验版本。
