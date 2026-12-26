# Johns Hopkins · Homewood 楼名、容量差异和步行依据

2026-12-26 复核。[校园图](https://www.jhu.edu/assets/uploads/2014/10/homewood_campus_map.pdf#page=1)的编号和网格只在这一版有意义。地图未标明确生效期，不能按网址年份定版。[IT 楼名代码表](https://jhfre.jhu.edu/wp-content/uploads/2025/04/APPENDIX-E-ADMINISTRATION-TABLE-BUILDING-DESIGNATORS-IT@JH-April-2024.pdf#page=5)第 5–7 页的 2024 年 4 月 Building Designator、JHU Building Code 为另一组字段。例子是 Gilman Hall 对应图号 31、F3、GI、0014。各栋常共用主校区通信地址，不用地址合并。同格不能认定为同楼，同楼也不能认定为同一教室。

## 将楼名与教室对应

`buildings()` 提供跟本次核查有关的 24 处图例。`lookup(label)` 只接受原名或 13 个核过的 Hall 简称。`room_references()` 用 [KIT-CATS 目录](HOPKINS_ROOMS.md)的 89 间为分母，其中 78 间能按简称配到图例，另 8 间有独立房号证据，3 间仍需确认。记录保留来源，不改变原库存和翻修提示。

- Greenhouse 113 所在的大图标记合并两栋，IT 表中 GR 0025 与 GS 0092 各自独立。Wyman Park 105N 有 1、2、3 栋候选。Mergenthaler 111 与数学系的 Jenkins 仅共同指向 Jenkins-Mergenthaler Hall 的候选图例，不据此跨翼调换。
- Bloomberg Center for Physics and Astronomy 在该图为 16 号，Bloomberg Student Center 为 17 号。[2025 教学论坛](https://teaching.jhu.edu/provosts-delta-teaching-forum-2025/)却把物理天文中心标成 17 号。以完整楼名与同场活动的 276 房号关联。[毕业典礼说明](https://commencement.jhu.edu/frequently-asked-questions/)确认物理天文中心的 272 房。其余 6 个房号按[物理天文系 2024 手册第 16 页](https://physics-astronomy.jhu.edu/wp-content/uploads/sites/11/2025/02/PA_Handbook_2024_1.pdf#page=16)的注册处管理教室交叉核对。上述资料无法确认秋季实际占用，无法把 IT 表的 BO 0046 和 BP 0051 分到每个房号。
- `capacity_checks()` 保留两份资料的容量原值和缺口。6 个共同房号仅 176 同为 34 座。168、172、178 的旧册值分别为 44、20、20，目录为 40、18、15。274、278 均为旧册 45、目录 48。275 只在旧册出现，不能代换 276。272 和 276 只在这两表中的目录出现。做敏感性检查可在两边都有数值时取较低值，不能当作校方调整结果。未加入系管教室或会议室。
- 数学系 136 个区间的楼名中，6 条按图名、112 条按简称匹配。仅写 Bloomberg 的 17 条与 Jenkins 的 1 条不可唯一定位。若直接以数学系楼名匹配设备目录，仍见旧版 135 条楼名候选，这两种检查的目标不同。

## 能回答哪些通勤问题

`transfer` 仅对给出的方向返回明确估算。校园图第 1 页图框标明 Mason Hall 至 Homewood Field 为 0.5 英里、步行约 12 分钟。搜索摘要曾把时长识别为 11 分钟，以核对过的原图及 PDF 文本层为准。[2025 暑期学院手册第 17 页](https://www.bme.jhu.edu/wp-content/uploads/2025/06/2025-JHU-ISPEED-Homewood-Campus-Handbook.pdf#page=17)给出 Wolman Hall 至 Clark Hall 约 5–10 分钟。[2023 手册第 17 页](https://ei.jhu.edu/wp-content/uploads/2023/06/JHU-ISPEED-Homewood-Campus-Handbook-2023.pdf#page=17)同样给出 Scott-Bates Commons 至 Clark Hall 约 5–10 分钟。两条都属于当年暑期项目，不能外推到任意教学楼对。没有把旧手册中的图号挪到新图。

`gap_minus_estimate` 只是给定间隙减去上述估算的范围。没有单独计入走廊、楼梯、电梯、无障碍出入口、施工、出发准备或迟到容忍。`verified_feasible` 一律留空。网格不用来推导距离或速度。具体路径应在[校方指路平台](https://jhfre.jhu.edu/about/maps-directions/wayfinding-app/)另核，采集端 TLS 校验未通过，未调低安全设置。跨校区另见[接驳车证据](HOPKINS_SHUTTLE.md)。

```python
from university.policies import hopkins_map as m
aliases = m.lookup("Bloomberg")
rooms = list(m.room_references())
both = list(m.capacity_checks())
route = m.transfer("Wolman Hall","Clark Hall",gap=7)
assert route["estimate"]["gap_minus_estimate"] == (-3, 2)
```

运行 `python -m university.policies.hopkins_map` 和 `python -m pytest university/policies/test_hopkins_map.py -q` 可离线复核。
