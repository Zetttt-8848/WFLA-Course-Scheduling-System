# UW–Madison · 2026 秋 FIG 同组课程和具体班次

[项目首页](https://figs.wisc.edu/) 面向新入学一年级，明确不招转学生。按[注册说明](https://figs.wisc.edu/choose/)需取得许可，一次登记全组指定班次，包括对应的讨论或实验。主研讨只对组内学生开放。各必选课的组内预留席位数原则上相同，退出通常整组退出，开学后可申请个别退课。以上是制度证据。项目首页给出的约 20 人是设计规模，未核实各组实际人数、席位、开放状态或退课情况。

## 直接复核

[目录](https://figs.wisc.edu/catalog/) 第 75 号 HTML 表给出全部组的编号、学科顺序、总学分、两门课标记和资格备注。[首组链接](https://figs.wisc.edu/26fig01) 的第 76 号表包含全部组逐课信息。按 fig_id 联结，不读取姓名和联系方式。对照两个视图核实每组的课程顺序、学分选项、两门或三门必选和特殊限制。目录开放席位列均空，保留未知。数字 ID 有间断，不以最大编号代替行数。

* 66 组分别有 15 组两门、51 组三门必选。183 个必选位置涉及 112 种课程标签、176 个不重复注册号。每组内两两生成 168 次课程对，忽略组号和顺序后为 164 种课程对。没有按每组 20 人加权。
* 另有 3 个课程选项，FIG 21 的 Plant Science 372、52 的斯堪的纳维亚语言课、56 的 Art Department 508。分别形成 10 或 11、6 或 10、9 或 10 学分。52 的可选语言共四种班次选择，未给注册号。FIG 40 的 Zoology 101 有额外可选讨论但未给时段。9、10、62 各注明 25 小时社区活动，未分配到每周或某门课。14 组注明特殊资格或审批，其他组仍需项目许可。
* 7 个必选注册号跨组重复。课名、组件类型、班次号均相同的明确计时组件里，27 种在多组出现。逐一核对重复项时段。注册号与组件不是一对一关系，同一讲授课可能搭配不同讨论班。跨组共同使用的组件不得重复产生教室、教师或座位。未覆盖校方可能另有的跨列合班。
* 必选课内 266 个组件时间块两端均标明上午或下午。13 个时间块缺一端或两端的午别，另 5 个在线组件未给时间。仅按本地周一至周五的半开区间核查已知时段，未见组内直接重叠。52 组全部必选组件时间明确，14 组仍有未知。未对日期范围、通勤、教室容量及组间坐席做假设。这里不能计算学生分班达标率。

## 可复用字段

`templates()` 返回按组迭代的 JSON 兼容字典。每组 `credits` 为项目学分选项，`restriction` 表示额外资格标记，`community_hours` 是单独活动小时。人数 `headcount` 和席位 `seat_limit` 保持 null。`slots` 中的 `class_number` 是该位置的注册号。`required` 为是否必选。每个位置的 alternatives 为互斥选择，每种选择内的 components 共同构成该班，明确注明的 optional_discussion 例外。组件 kind 与 section 只在原文直接给出时填入。时间明确的 start、end 为当地午夜起分钟数，R 为周四。信息不全时检查 status 和原始 meetings 字段，不要把无时间等同异步。

`pair_rows()` 每个必选课对一行，保留组、学期、双方课号与注册号，headcount 一律未知。共享讲授与多组重复号码见 `wisconsin_figs.json` 的 controls。以下命令分别离线验证、联网重读四个官方页面、检查异常数据与时段边界。联网使用 BeautifulSoup。

```
python -B -m university.census.faculty_detail.extension.wisconsin_figs check
python -B -m university.census.faculty_detail.extension.wisconsin_figs replay
python -B -m pytest university/census/faculty_detail/extension/test_wisconsin_figs.py -q
```
