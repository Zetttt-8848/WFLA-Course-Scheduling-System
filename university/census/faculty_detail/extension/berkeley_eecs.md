# Berkeley 2026 秋 · EECS 班号与登记截面核对

本批通过校方 Class Search 直接复核[原院系公开课表研究](../../../policies/BERKELEY.md)的九个讲课班号，另取 COMPSCI 61B、61C、70、161、162、170 的 001 讲课，并读取全部 Associated Sections。学院和课程页面不在同一时点采集，限额变化缺精确生效日期。复查结果独立于原先的早期索引，保留两种版本。

## 两次读数

|班号及网页|早期索引上限|本次网页上限|本次登记|
|---|---:|---:|---:|
|[29147 COMPSCI 61A](https://classes.berkeley.edu/content/2026-fall-compsci-61a-001-lec-001)|1,400|1,750|1,465|
|[29724 ELENG 66](https://classes.berkeley.edu/content/2026-fall-eleng-66-001-lec-001)|280|325|306|
|[30514 COMPSCI 169A](https://classes.berkeley.edu/content/2026-fall-compsci-169a-001-lec-001)|120|120|104|
|[29087 COMPSCI 188](https://classes.berkeley.edu/content/2026-fall-compsci-188-001-lec-001)|252|545|449|
|[28976 COMPSCI C182](https://classes.berkeley.edu/content/2026-fall-compsci-c182-001-lec-001)|208|205|204|
|[30616 EECS 183](https://classes.berkeley.edu/content/2026-fall-eecs-183-001-lec-001)|100|100|97|
|[29078 COMPSCI 189](https://classes.berkeley.edu/content/2026-fall-compsci-189-001-lec-001)|481|520|519|
|[29182 COMPSCI 289A](https://classes.berkeley.edu/content/2026-fall-compsci-289a-001-lec-001)|0|60|57|
|[34231 ELENG 117B](https://classes.berkeley.edu/content/2026-fall-eleng-117b-001-lec-001)|10|6|7|

15 个讲课各有一个班号。按原目录区间，低阶 5 班 3,469 人次、上限 4,006，高阶 9 班 2,078 人次、上限 2,336，研究生编号 1 班 57 人次、上限 60。编号仅用于课程分层。不得将修课人次视为独立本科生人数，也不能把同室或本研合开的两个上限视为两套独立师资与场地。公开登记超过上限的情况也原样保留。

## 关联班核对

- 院系原表筛出 369 个 CCN，本次公开页也为 369 个，集合完全一致。逐一比较课程号、班别、组件和周时钟地点，仅 [29603](https://classes.berkeley.edu/content/2026-fall-compsci-61a-999-dis-999) 不同。原表没有时段，当前显示周日 00:00–00:01。全部 17 个 999 系列均排除可用上课时刻。其余 352 班有报告时刻，不表示这些班可选。
- 13 门课的关联班在每类组件下都把全部登记记在一个 999 系列班号下。例如 61A 有 47 个讨论和 44 个实验，两个 999 系列各登记 1,465，其余均登记 0。不能判定这些讨论或实验实际上无人参加，不能把三个 1,465 相加，也不能分摊到实体小班。
- C182 的 8 个讨论登记全部为 0，讲课有 204 人次，差额未明。117B 的 [101](https://classes.berkeley.edu/content/2026-fall-eleng-117b-101-lab-101)、[102](https://classes.berkeley.edu/content/2026-fall-eleng-117b-102-lab-102)、[103](https://classes.berkeley.edu/content/2026-fall-eleng-117b-103-lab-103) 实验登记 3、3、1，合计与讲课相符。103 的网页上限为 0、剩余 −1。四个独立核验子班的日期均为 8 月 26 日至 12 月 11 日，日期包含复习周，其他 350 个子班没有面板日期。
- [61B](https://classes.berkeley.edu/content/2026-fall-compsci-61b-001-lec-001) 的剩余 179 中，178 为未预留，1 留给计算机专业新转学生。169A 的 16 中，13 为未预留，3 需许可。EECS 183 的 3 中，2 未预留，1 留给非 EECS 的已定专业工程学生。289A 的两个研究生类分别 4、3，总剩余却为 3，分类之和大于总数 4。类别可能重叠或口径不同，未作强行修正。网页的 Open Reserved Seats 小标题后首项有时是未预留项，故本批逐个读取标签及数值。每项空位不构成实时选课许可。

## 接口和来源

`class_rows()` 读取班号唯一的历史汇总。讲课指向自身，子班用 `lecture_number` 引用讲课。保留 `mode_display`、`open_categories`、原始 `meetings`、安全过滤后的 `usable_clock`、九个已查案例的 `prior_index`，以及与院系表对照的 `timetable_differences`。分类中 `reserved_for=null` 特指明确标为未预留的空位。星期 MTWRFSU，时间为本地午夜起的分钟值。课程时钟并不证明可复用的物理座位、教师空闲或实际小班登记。

`progress_rows()` 仅记公开截面。JSON 内同名 `sources` 与 `facts` 对应 15 个讲课页、15 个关联面板、4 个独立子班页。时间戳与摘要用于复核。原院系文件通过 `university.policies.berkeley.sections()` 独立读取。未采集个人名册。日常离线核查即可，联网复核需 BeautifulSoup。

```
python -B -m university.census.faculty_detail.extension.berkeley_eecs check
python -B -m university.census.faculty_detail.extension.berkeley_eecs replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_eecs.py -q
```
