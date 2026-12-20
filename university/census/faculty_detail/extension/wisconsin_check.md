# UW–Madison 2026 秋 FIG 时段二次取证

2026-12-20 复核[项目课表](https://figs.wisc.edu/26fig01)中的 14 组时段缺口。下表注册号属于课程槽，比如 27210 包含讲授和讨论两个组件。R 代表周四。地点范围为 UW–Madison 项目，未核实各班楼室与具体起止日期。

|FIG|注册号|课程与组件|已公布周日历|仍缺信息|
|---|---|---|---|---|
|23|16413|Communication Arts 200 LEC 1|TR|终点午别|
|24|17419|Entomology 375 LEC 1|R|起点午别|
|28、67|27207、27210|Counseling Psychology 237 LEC 1|T|终点午别|
|36|14762|Biology 151 LAB 402|M|两端午别|
|47|31006|Classics 102 LEC 1|MW|起点午别|
|53|31530|Computer Sciences 220 LAB 313|R|起点午别|
|56|11085|Art Department 212 LAB 1|MW|终点午别|
|59|20078|Interdisciplinary Courses (Engineering) 170 LAB 308|R|两端午别|
|60|12746|Chemistry 103 DIS 383|T|起点午别|
|63、64、66、67|17131、17132、17134、17135|Nursing 105 LEC 1|仅标在线|无周次日时|
|65|33048|Nursing 590 LEC|仅标在线|无班次后缀和周次日时|
|65|33048|Nursing 590 SEM 4|M|两端午别|
|66|17134|Nursing 105 DIS 305|M|两端午别|
|67|27210|Counseling Psychology 237 DIS 306|W|终点午别|

同一课程、组件类型与班次后缀在该项目其他组中也没有完整时刻。13 处午别缺口有 12 个不同键，5 处在线缺口有 2 个不同键，共涉及 15 个注册号。无后缀的班次不可据此与其他班合并。资料未区分同步与异步在线。未将大课的作息应用于讨论课和实验，未根据学校标准节次补齐时刻。选修 Art Department 508 和 Zoology 101 可选讨论不进入上述必选统计。

[注册处的公开查询入口](https://registrar.wisc.edu/course-search-enroll/)与[访客说明](https://kb.wisc.edu/registrar/15259)可定位到[公开选课页](https://public.enroll.wisc.edu/search)，本轮常规读取未获得班表。[课程时间及教室报表的说明页](https://search.data.wisc.edu/specifications/30486)仅说明字段和联合班查法。项目详情页第 77 号描述表也未提供这些组件的完整时间。尚未从第二份可核验的官方课表补齐任何项，不能据此断言学校未安排这些课。

从仓库根目录运行 `python -B -m university.census.faculty_detail.extension.wisconsin_check` 重建 18 行核对清单。各行含完整原始时段串、星期、组件后缀和重复键次数，二次班表及确认时刻留空。原始课表可用 `wisconsin_figs replay` 模块命令重读，详见[首轮说明](wisconsin_figs.md)。本清单只重算既有缺口，不增加证据覆盖计数。
