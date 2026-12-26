# Berkeley 2026 秋 EECS 单间教室和逐时段复核

2026-12-26 分别读取[院系课表](BERKELEY.md)的 775 个 CCN 与[独立 Class Search 快照](../census/faculty_detail/extension/berkeley_eecs.md)的 369 个 CCN。保留两次取数日期。新联结不保存任何个人信息或人数分子，班别上限与教室上限分别提供。

## 怎样用于联合排课

以 `(ccn, occurrence)` 键逐行查表，`occurrence` 从 1 起。一个 CCN 同一周可以包含多次必到时段，须成组检查。`meetings()` 共 783 行，732 行有时刻，721 行有具体地点。46 个 999 系列占位和 5 个未定班均无可用时段。`search` 非空的 371 行对应 369 个 CCN，其中 15 个主班，354 个面板关联班。唯一表间时刻差异是 29603 的午夜占位，未解除排除。`search.dates` 是该 CCN 独立页面明示的日期区间列表，空列表表示未取得，不能把讲课的日期复制到所有子班。

- 141 个观测房间键有 121 个保留静态上限，共涉及 472 行。其中 270 行还可以查到 `search.limit`。这两个数值不要求相等，也不推断出勤率。COMPSCI 61A 的 29147 讲课在 Wheeler 150，教室上限 744，同期快照班限 1,750。没有实际到场证据，不能据此判断超员。
- `concurrent()` 按具体房间及共同星期检查正长度相交，生成 152 对，全部起止、星期完全相同。保留全部原键和双方课号，禁止直接叠加班额或将每一对判为违规。Cory 125 周三 11:30 的 29766、29197 和周五 08:00 的 29768、30090 分属 ELENG 64、105。周四 11:30 的 29650、29880、29888 涉及 ELENG 113 和 213A。现有资料无法判断分区、共同授课或另行分配。没有向不同时间、无具体地点或仅跨列名称相似的班次扩散关联。

## 楼室和权限

[EECS 预约目录](https://eecs.berkeley.edu/resources/facilities/room-reservations/book/)和[设备服务目录](https://esg.eecs.berkeley.edu/av-facilities-and-services-by-room-2/)中的 bCal 记录一致，Cory 293、521、540AB 分别有 30、52、55 席并配投影。56 个时段据此匹配，521 仍沿用同一房间键。预约需要确认。540AB 依预约系统合并名称保留，不拆成两间可同时重用的教室。

[RTL 教室目录](https://classrooms.berkeley.edu/classroom-database)逐室交叉核对 10 间的设备、座位和上次改造年月，具体网页在 `rooms()` 的 `supplement.sources`。UAB 100、125 上次更新于 2026 年 6 月，分别列 400、32 席。Stanley 177、Morgan 109、Wurster 102、Wheeler 212 分别列 45、40、61、122 席。Wheeler 120 和 204 的 RTL 座位与原 ODAC 最大值一致，分别为 40 和 54，但 ODAC 标准值分别为 45 和 56，冲突尚未消除，继续排除 11 个时段的上限。Jacobs 310 仅核到院系管理身份。

[当期实验室支持表](https://esg.eecs.berkeley.edu/lab-assignment-fall-2026/)覆盖 8 月 26 日至 12 月 11 日。此为支持窗口，不是每班开课日期。Cory 105、117、119、125、140、204、218 共匹配 83 行。按课号和 LAB 类型检查，35 行同名或 EE 对 ELENG，39 行只有简写、合并标签或可能的变体，另 9 行保留无匹配。111/117 是支持表中的一组，实际课表为 117 时不替换为 111。名称对照不证明实验配套或代码等价。

[ESG 权限说明](https://esg.eecs.berkeley.edu/)注明已登记实验班的学生通常学期初获卡授权，迟注册或特殊情况可能需要单办。[教学实验设备目录](https://inst.eecs.berkeley.edu/~inst/iesglabs.html)以预算工作位统计，含自带设备的位置。保留六间的参考值，例如 105 列 0、140 列 26，均不转为班额或可用座位。Cory 119 目录与[单间设备页](https://inst.eecs.berkeley.edu/cgi-bin/clients.cgi?choice=119cory)关于电脑数量不一致，本批不按电脑台数推导容量。

[Gateway 预约说明](https://cdss.berkeley.edu/reserve-space)覆盖七间地下教室和两间讲堂，对应 122 和 28 个时段。申请此类空间要求至少提前七个工作日，星号标出的普通教室限该楼使用者预约。该说明仅用于场地申请，不能推出学生注册限制。容量页要求 CalNet，未登录。其他未查到的容量与可用性保持未知。

~~~python
from university.policies import berkeley_space as b
spaces = {r["room"]: r for r in b.rooms()}
observations = list(b.meetings())
pairs = list(b.concurrent())
assert spaces["Cory 140"]["nominal_ceiling"] is None
assert sum(r["ccn"] == "34232" for r in observations) == 2
~~~

~~~sh
python -B -m university.policies.berkeley_space
python -B -m pytest -q university/policies/test_berkeley_space.py
~~~
