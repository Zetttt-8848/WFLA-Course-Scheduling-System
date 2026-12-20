# 公开课表与教室证据快照

本目录按学校域名组织 2026 秋的公开时段和教室资料。仅提取代码、钟点、日期、地点、容量及结构化提示。校历见[逐校政策](README.md)。教室座位数不能直接当作班次名额。班次有固定钟点也无法证明对某位学生开放。

## 读取

~~~sh
python -m university.policies.offerings
python -m pytest university/policies/test_offerings.py -q
~~~

~~~python
from university.policies.offerings import meetings, rooms, section_key

places = {r["room_id"]: r for r in rooms("illinois.edu")}
for row in meetings("illinois.edu"):
    if row["ref"] == "30094":
        print(section_key(row), row["days"], row["start"], row["end"])
        print(places.get(row["room_id"], {}).get("capacity"))
~~~

上例从 [Illinois 课表](https://courses.illinois.edu/schedule/2026/fall/CS/100) 的 CS 100 班号 30094 读出周四 15:30–16:45。与[注册处通用教室表](https://www.registrar.illinois.edu/faculty-staff/course-catalog-and-scheduling/classroom-capacities/) 按教学楼与房号严格匹配，得到 Campus Instructional Facility 3039 的标称容量 300。这个数字没有说明注册上限、预留席位或该房间的其他占用。

| 2026-12-20 资料快照 | Illinois Urbana-Champaign | Caltech |
|---|---:|---:|
| 课表中的课程标识 | 4,441 | 459 |
| 班次键 | 12,826 | 2,621 |
| 去重后时段行 | 13,627 | 2,748 |
| 固定星期与钟点 | 10,450 | 481 |
| 固定且有日期 | 10,298 | 0 |
| 固定且能查到房间记录 | 4,083 | 49 |
| 每行均有日期、固定钟点及匹配房间的班次键 | 3,904 | 0 |
| 教室或会场目录条目 | 309 | 20 |
| 明确单一容量的条目 | 309 | 19 |

两份课表混合本科、研究生及其他类型，涉及线上、异地和未定时间的班次。**不能把这些计数作为本科需求分母、成功分配数或房间可用数。** 校内资格、先修、排除条件、学生请求、教师可用性和逐时段设备可用性仍待授权数据。一个班次键内的所有时段应整体检查。其他班号的附加实验与讨论仍须查联选规则。相同时间地点也不能单独证明是合班。

## Illinois 的提取方法

[技术服务部门公开 API 说明](https://answers.illinois.edu/88215) 指明课程和课表数据可由公开接口读取。[秋季学科清单](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall.xml) 列出 186 个学科，本版已读取全部 186 份学科级联数据。这里的完整性只针对该版公开索引。目录外、未发布、取消、限制或尚未进入课表的条目未必出现在清单中。索引域名指学校，不能据此断言每节课都在主校区。

- 每条记录按学校、学科、课程和 CRN 组成 section_key，index 从 1 编号。type 为公开组件代码，type_label 为类型名。status_code 原样保留 sectionStatusCode，不推断剩余名额或注销状态。
- meetingDateRange 明列时优先于班次首末日期。单日会面保留当天。date_basis 为 meeting 或 section。两个日期为空表示缺证据，不能补满全学期。超出常规校历范围时应另查特殊学段。
- clock_status 为 fixed、arranged 或 unknown。3,176 条 ARRANGED 不能按空闲处理，另有 1 条缺完整时间。在线课与异步课不能画等号。以原始类型和时间证据分别处理。
- nominal_credits 是课程层的学分字段，section_credits 是具体班次所列学分。undergraduate_hours 与 graduate_hours 仅在明确写出对应学时的结构中记录数值或选项。课程层有 1,090 项明确本科计分表述。不能按课程编号补全层次，更不能据此推断各班对所有本科生开放。
- cross_list 仅保留原文 Same as 中能直接读出的代码。components 记录明确成对选课的文字线索。co_requests 只提取强制同时注册且列明课程和五位班号的条目。section_flags 及 course_flags 标示原文存在限制、审批或备注字段，以及已辨认的提示。限定生效时间、专业、群体和豁免未完整编码。空集合表示未提取到相应结构。
- 回归测试逐一对照原基线 Illinois 的 825 行，按学科、班号与序号定位，钟点、星期、日期、课程和班别均一致。新提取没有改变原基线分母。

## Caltech 的提取方法

[注册处课表页](https://registrar.caltech.edu/schedules) 链接的 [FA 2026–27 公开课表](https://schedules.caltech.edu/FA2026-27.pdf) 标明 2026-11-13，共 118 页。按 [注册处缩写表](https://schedules.caltech.edu/abbreviations.html) 区分 A 待定与 OM 组织会议。程序据第 3 至 118 页的坐标列读取，先核对文件散列、页数、课表日期和版面。原表有 2,908 条时间列记录，去掉同一课程、班次、时刻与地点的 159 条重复展示及第 58 页一条没有班号的报表注记。分页延续的会议各自保留。

- 2,223 条待定和 44 条组织会议单独标识。组织会议即使列明钟点，也不按每周常规授课重复。逐班日期未刊，其他日期只能作为另行标出的情景输入。
- 课程号中的斜线组合原样保留，格式统一为科目组合、空格、编号。ref 为课程与节号拼成的本地键，不冒充学校注册号。nominal_credits 原样保留课表的单位代码。
- [会场目录](https://www.directory.caltech.edu/Auditoriums) 的楼名按课表首页代码对应。只统一明确等价的地点写法，保留原有前导零。容量为范围时不取中点。Beckman Auditorium 与 Beckman Institute Auditorium 分开记录。

## 重建及校验

读取已有资料无需网络或第三方包。自行更新公开资料需要 Beautiful Soup，Caltech 另需 PyMuPDF。下列可选命令把新版本放入单独目录，已有输出会被拒绝。请使用实际采集日期，缓存不得与交付目录混放。对新版 PDF 须先核准新版坐标和字段。

~~~sh
python -m university.policies.extract_public illinois.edu --cache tmp/new-il --dest tmp/new-snapshot --version 2026-12-20 --fetch
python -m university.policies.extract_public caltech.edu --cache tmp/new-ca --dest tmp/new-snapshot --version 2026-12-20 --fetch
~~~

去掉 --fetch 时仅读取已有本地输入。Illinois 缓存包含 index.xml、rooms.json 及按科目保存的字段筛选后 XML 和来源摘要。Caltech 可读取本地 schedule.pdf 和 rooms.json，联网模式在内存中处理 PDF。程序不会持久化原始人员名单及课程介绍。若学校更新网页或接口，重建结果可能不同。公开数据逐行抽取，不保证等于同一毫秒的教务状态。

public 下的 index.json 记录适用范围、采集版本、来源、字段顺序、分片条数及 SHA-256。每片 UTF-8 JSONL 小于 800 KiB，每行是按 schema 顺序排列的值。用 API 读取时按 LF 标准化后检查散列与行数。room_id 只在该校目录可按规范化教学楼和房号精确匹配时给出，location_id 可记录尚无容量证据的位置。两个标识均须和 school_id 一起使用。
