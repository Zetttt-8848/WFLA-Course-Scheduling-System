# UW–Madison 2026 秋 FIG 未排组件的逐项追踪

2026-12-26 按[校方 FIG 课表第 76 表](https://figs.wisc.edu/26fig01)原快照和[原实验的登记输入](../madison/design.json)复核。**本轮新增直接确认的班次时刻为 0**。下面给出可重放的时间解释，原 27 个未排实体组件仍按[原实验](../madison/README.md)封存。

原实验的 248 个实体组件中，27 个因时刻或实验室资料不足而未安排，对应 31 个课内组件位置。其中 16 个实验班没有实验室证据，13 个组件缺至少一端午别（包括 1 个选修），有 4 个同时缺实验室和午别。另 2 个线上讲课组件没有时刻。与[首轮核对](../census/faculty_detail/extension/wisconsin_check.md)的计数差别来自实体组件去重、纳入选修和另计实验室缺口。

| 累计解释 | 新增可解释的组件时刻 | 必修时刻填全的组 / 66 | 仍缺组件 | 受阻的必修组 | 原资源生成器的模拟岗位数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `direct` 原始两端明示 | 0 | 52 | 27 | 22 | 129 |
| `same_day` 同一日内结束晚于开始 | 6 | 58 | 23 | 20 | 130 |
| `coattendance` 还要求不与本组明示必修重叠 | 7 | 59 | 22 | 19 | 131 |
| `bounded` 再以样本中明示边界限制 | 13 | 61 | 18 | 19 | 132 |

表中“受阻”只考虑组件还缺时刻或实验室，尚未检验学生选课、教室、通勤和教师间的联合可行性。每行重建资源均用 32 间普通教室，但岗位数量会变动。直接比较不同解释的结果时，应单列教师岗位变化，不能据此称原岗位下服务人数改善。这里未运行分班，也没有新增岗位、容量或任课权限的观测。

## 证据与条件的边界

[注册处会议字段](https://kb.wisc.edu/registrar/118645)分别记录开始、结束、上课日与地点。每个缺午别的端点分别枚举上午和下午，按当地午夜起分钟数保留所有正时长、同日的候选。这个同日条件不允许跨午夜，仍属解释条件。没有把遗漏端点直接补成另一端的午别。以下是恰有一个同日解释的 6 项。

| 实体班号 | 注册号与位置 | 日期模式 | 唯一同日解释 | 仍缺实验室 |
| --- | --- | --- | --- | --- |
| F091 | 16413 讲授 1 | TR | 12:00–12:50 | 否 |
| F093 | 17419 讲授 1 | R | 09:00–10:45 | 否 |
| F174 | 31006 讲授 1 | MW | 08:25–09:40 | 否 |
| F199 | 31530 实验 313 | R | 08:00–09:15 | 是 |
| F210 | 11085 实验 1 | MW | 11:00–13:30 | 是 |
| F217 | 12746 讨论 383 | T | 08:00–09:15 | 否 |

[项目规定](https://figs.wisc.edu/choose/)要求同时注册整套指定课程。若再要求每一次必修都在同一教学周内完整出席，F111 周二 07:45 的两个结束候选中，21:00 与第 28 组 F110、F112 和第 67 组 F122 的已知必修重叠，仅余 09:00。两条注册号 27207、27210 共用这一次讲授。这一步对照的是已知必修，不包含在线日期、调课、短学段或豁免。F237 的周三 07:45 仍有两种解释，不能照抄同课程的周二讲授。

样本中最早明示起点为 07:45，完整明示的组件最长 180 分钟。若额外假定两个界对未知项也成立，可再确定 F142、F211、F213、F232、F234、F237 六项。`F211` 为选修。[UW-6057](https://policy.wisc.edu/library/UW-6057) 明确将教学实验室排除在普通教室适用范围之外，护理学院也不适用标准课时安排。样本界不具有校规效力。F223、F231 只标在线，所有解释都不将其改为异步。

[公开选课入口](https://registrar.wisc.edu/course-search-enroll/)有访客说明，本轮该站 robots 请求返回 403，未继续读取。公开[化学楼介绍](https://chem.wisc.edu/building-info/)能定位教学实验楼层，未指明每个 FIG 实验班的房间、班额或授权。未访问内部顾问看板、选课账户、个人班级名单，也未采集教师资料。

## 离线复核

`audit()` 给出每个实体班的 `id`、原始组件 `original`、来源和 `links`。每条位置有 `fig`、`slot_index`、`alternative_index`、`meeting_index`、`class_number`、`required`、表列 `column` 和 `raw`。下标从 0 开始，注册号归属整门课槽。`choices` 为同日候选，含已知必修冲突的具体实体班号和组号。`recoveries(layer)` 只返回新增的解释，按实体班号索引。`updated_groups(layer)` 在新副本上改动这些组件并重算组内时刻完整度，保留原始 `meetings` 文本和受影响组的 `scenario_clocks` 标记。两者默认 `direct`。下游实验必须记录 layer 并单独登记。

~~~python
from university.policies import madison_fig as m
from university.madison.instance import structure

groups = m.updated_groups("same_day")
records, courses, pools, provenance = structure(groups)
assert len(records) == 248
assert "F111" not in m.recoveries("same_day")
assert m.recoveries("coattendance")["F111"]["end"] == 540
~~~

~~~sh
python -B -m university.policies.madison_fig
python -B -m university.policies.madison_fig --links
python -B -m pytest -q university/policies/test_madison_fig.py
~~~
