# Johns Hopkins · Homewood 技术教室与容量核对

[Homewood 注册处](https://studentaffairs.jhu.edu/registrar/general-pool-classrooms/)把教室设备查询引向 [KIT-CATS Classroom Search](https://classrooms.johnshopkins.edu/classroom-search/)。2026-12-26 按校方页面公开检索索引，逐项核对 89 个不同场地标签。索引当日标为当天采集。取每个标题后的 Capacity、教室类别和设备标签，以页面同条附带的名称和容量重复值交叉核对。直连站点 robots 查询返回 403，未直接抓取教室站或访问受限预约系统。可用[数值和标签表](hopkins-rooms.json)定位复核。网页没有明确生效学期。

## 解释和例外

- 17 个楼名标签，名义容量共 4,929 座。73 间标示教师电脑，14 间要求自备，2 间学生电脑实验室。楼名只是目录中的文本标签，不能由此核实园区边界或实时可用性。注册、会议或其他活动还须遵守[注册处的审批与时段规则](https://studentaffairs.jhu.edu/registrar/faculty-staff/classroom-reservation-2/)。
- [机房专页](https://classrooms.johnshopkins.edu/types-of-rooms/computer-labs/)写明 Shaffer 1 翻修。[Shaffer 001 详情](https://classrooms.johnshopkins.edu/classroom/shaffer-1/)仍列 32 座与学生电脑，显示器替代投影。按该页 URL 和保留前导零的标题关联同一空间。未见施工起迄，无法判定 2026 秋各天是否能用。保守筛查先隔离，余 88 间、4,897 座，其中仅 Krieger 108 明列学生电脑，30 座。未核工作站实际数量与软件可用性。
- 另外核对 [Hodson 110](https://classrooms.johnshopkins.edu/classroom/hodson-110/) 460 座、[Remsen 1](https://classrooms.johnshopkins.edu/classroom/remsen-1/) 326 座和 [Gilman 132](https://classrooms.johnshopkins.edu/classroom/gilman-132-nolan-room/) 58 座。旧设施表的 2003 年 Hodson Hall Auditorium 约 500 座与本版不相加。不能仅凭数字相近或同栋楼认定同一房间。
- `room_id` 是本版房间键。Gilman 132、Krieger 309 省去描述性尾注，Shriver Hall Boardroom 简记为 Shriver Boardroom。完整校方标签保留在 `published_label`。001 和 1 不作普遍互换。按[数学系先前时段](TERM_TABLES.md)的楼名匹配，仅对 Remsen Hall、Shriver Hall 两项移除 Hall 后缀。136 个时段中 135 个能匹配到候选楼标签，Jenkins 未并入 Mergenthaler。楼名与可容纳单班上限只提供候选，不能据此确认实际上课教室。
- 设备只收录正向记载。`lectern_pc` 指内置电脑，`student_pcs` 指学生电脑，`hdmi` 与 `wireless_presentation` 指两种笔记本连接，`projector`、`screen` 分别指投影和幕布。`doc_cam` 指实物展示台，`camera` 是内置摄像头，`ceiling_mic`、`wireless_mic` 区分麦克风，`conferencing`、`zoom_cart`、`epiphan` 分别记录会议录制功能、推车和专用设备。Greenhouse 113 的类别带授课电脑，但设备标签没有内置电脑，`instructor_pc_needs_review` 标真，不填入缺失标签。未列标签不能作为没有设备的证明。

## 使用

```python
from university.policies import hopkins_rooms as h
all_codes = list(h.rooms())
inventory = list(h.rooms(screened=True))
labs = list(h.screen(30,require={"student_pcs"}))
matches = list(h.math_references())
```

`rooms()` 默认返回所有原标签。`screen` 按给定人数、楼名、明确设备做局部筛查，默认先隔离翻修标签。`math_references` 只用数学系公布的单班分母，不合并讲课和讨论，不检查同时占用。确认过的房源、空位及实际人数仍留空。离线运行 `python -m university.policies.hopkins_rooms`，检查 `python -m pytest university/policies/test_hopkins_rooms.py -q`。
