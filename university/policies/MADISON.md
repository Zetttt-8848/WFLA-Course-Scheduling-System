# UW–Madison · 2026 秋通用教室与课间转场

[注册处通用教室表](https://registrar.wisc.edu/fall-classroom-list/)于 2026 年 12 月 2 日更新。复用[原 361 个教室键](FACILITIES.md)，覆盖 38 个楼名。356 间在用，Birge 145、Chem B344、Grainger 1295、Science 180 和 Science 360 五间明确停用。[校园地图](https://www.map.wisc.edu/buildings/)列楼名和编号，保留 38 个对应候选及 0087A 这类字母后缀。简称与地图名称由本研究对照，未经注册处逐室确认，不能直接拼成 SIS 场地键。

[注册处分配说明](https://registrar.wisc.edu/classroom-scheduling/)列出的考虑因素包括要求的设施、容量、院系授课时间分布和院系所在楼。指定教室并不保证获配，期末考场另行安排。下列筛选只是名义空间核查。**没有公开证据把这些教室逐一分配给指定 FIG，也没有查到逐时空置、学生在场人数或设备开放许可。**

## 设施和用途

* [注册处 2026 年 3 月 27 日版](https://kb.wisc.edu/registrar/107428)解释申请属性。布局按秋季表保留，另从明确标签给出 01 写字板椅、06 可移动座椅、07 桌子、08 协作布局、11 电脑内容展示等正向证据。协作布局不会自动获得投影设备。17 文件摄像头、22 课堂录播、30 大型书写面、36 遮光及 40 地图需另核。40 仅供学科代码 416 和 360 申请，45 已停用。没有公开依据的属性为未知。普通教室可书写面的五项例外均保留待核。
* [Grainger 目录](https://wsbroombook.sites.wisc.edu/room-finder/)按 West Classroom、GA 和原房号逐一对应 25 间，保留讲台电脑、无线投屏、摄像、麦克风、录播等 13 项数据及座椅可调标记，来源未标明学期。其 2080 列 138，秋季表为 135。1295 即使可供活动查询，秋季仍标为停用。
* [Morgridge B2550 的 7 月 10 日设备页](https://kb.wisc.edu/morgridgehall/151978)列投影、文件摄像头、课堂录播等，并写 80 席，秋季表为 78。[楼内说明](https://kb.wisc.edu/morgridgehall/search.php?cat=15782)将 2516、2522、2532、2538 所在的二层通用教室在 17:30 后交由 Commons 管理，应核对具体预约权限。未推断此后可用或禁用。
* 静态筛选从 361 间中去掉 5 间停用和 2 间容量冲突，得到 354 间候选。要求 20 席和录播时目前只返回 Grainger 1100 与 2120。校方通用指南称有超过 50 间具备录播，显示逐室公开证据仅覆盖一部分。结果为空不证明无符合条件的教室。

## 转场时间

[校方出行无障碍指南](https://mcburney.wisc.edu/apply-for-accommodations/temporary-conditions/)以 15 分钟为普通课间，指出使用预约接送时预留至少 30 分钟可能更现实。这两者都不是任何两间教室之间的保证耗时。[2027 会议指南](https://ifss.wisc.edu/btaa-summit-2027/)提及不少步行行程为 5–15 分钟，施工和远距离路段可能更长，不回填为秋季实测。

[交通部门单页](https://transportation.wisc.edu/wp-content/uploads/sites/28/2019/02/PedestrianHandout.pdf)的文件元数据为 2019 年，列五个平均步行示例。其中 Memorial Union 至 WARF 为 23 分钟、至 Camp Randall 为 16 分钟。只按原方向保留有明确端点的历史示例，不能套给其他楼宇或按直线距离推导无障碍路线。楼内上下层、换乘等待、天气与实际授课地点均未证实。

## 离线调用

```python
from university.policies import madison as m
rooms = list(m.rooms())
examples = list(m.walk_examples())
screen = list(m.screen(20, features=["lecture_capture"]))
assert all(r["available_at_time"] is None for r in screen)
```

`python -m university.policies.madison --walk` 查看转场参照。 `python -m university.policies.madison --seats 20 --feature collaborative --feature laptop_display` 查看组合筛选。 `python -m pytest university/policies/test_madison.py -q` 复核分母、冲突和缺失项。补充来源和版本见 `madison-rooms.json`。未访问身份系统、预约表或需校内权限的设备信息。
