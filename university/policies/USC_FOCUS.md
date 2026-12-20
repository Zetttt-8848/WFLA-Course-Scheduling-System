# USC 秋季 2026 · 注册组件、资格和集中期末

同一课号的组件都能注册、能按时到达、实际参加了某次测验是三个不同问题。这里从[秋季公开班表](USC_CAMPUS.md)选出 7 门课、361 个独立班号。所有关联均以 2026 秋和原始五位班号核对。班表在授课结束后采集，显示分母只能支持静态上界试算，不代表选课时有位，更不代表教室或教师可排。

## 公开名单能说明什么

[注册指引](https://academicprograms.usc.edu/wp-content/uploads/2025/08/AEA-Navigation-Guides-Course-Types.pdf)要求在多组件课里每种类型各选一个。[注册帮助](https://ask.usc.edu/s/article/000002229)提示要在所选讲课下找匹配的讨论、实验或测验。公开表没有逐对 WebReg 授权结果。两种试算供敏感性核对，都不签发组合许可。

| 课号 | 讲课 / 讨论或实验 / Quiz 分母 | 所有组合 | 按显示顺序保留 | 两种分母上界 |
|---|---|---:|---:|---:|
| CSCI 170 | 220 / 250 / 220 | 10 | 10 | 220 / 220 |
| CSCI 201 | 210 / 159 / 210 | 5 | 5 | 159 / 159 |
| CSCI 270 | 240 / 240 / 240 | 2 | 2 | 240 / 240 |
| ENGR 102 | 388 / 384 / 350 | 48 | 16 | 350 / 350 |
| MATH 125 | 585 / 562 / — | 276 | 23 | 562 / 561 |

第一种试算使用讲课和子组件的笛卡尔积，上界为每个组件类型分母和的最小值。第二种将每组连续讲课与紧跟的讨论或实验配在一起，逐组取两侧较小值再求和。唯一 Quiz 在两种情况下均作为全组共用的假设上界。若 Quiz 不约束同一席位池、具体配对不同、另有跨列或校方额外限制，这些上界须重新计算。两个结果都忽略个人资格与日程冲突。

* [CSCI 170](https://classes.usc.edu/term/20263/catalogue/program/CSCI/school/ENGV) 的 30121 在周一三 11:00–12:20，29953 在周二四 12:30–13:50。连续两讲座后才是五个周五讨论。29954 与 29980 同为 12:00–13:50 但班号不同。无法确定哪个讨论对应哪个讲座。30027 周二 19:00–20:50 只确认预留时段。201 的 30028 及 270 的 30029 明写 TBA。相关课号链接及 001 的逐班日期见[面板核查](USC_DIALOGS.md)。
* [ENGR 102](https://classes.usc.edu/term/20263/catalogue/program/ENGR/school/ENGV) 的 28645 在三讲课之前，时刻栏为空。讲课全为周一 18:00–18:50，讨论按行序划分为 6、6、4 个。[新生项目](https://viterbiundergrad.usc.edu/freshman-academy-102/)提到全体讲座与每节两名高年级教练，不能据此绑定 Quiz、时间或具体人力。
* [MATH 125](https://classes.usc.edu/term/20263/catalogue/program/MATH/school/DRNS) 的讲课均在周一三五，讨论分布在周二或周四。按行序分组时 39477 的两个讨论合计 49，讲课 48。39498 讲课 49，仅跟一个 39499 讨论 25。面板附带的相邻课号不揭示完整先修逻辑。[分级与许可指南](https://dornsife.usc.edu/mathematics/registration-faqs/)含校内考试、AP 和 IB 等多条路径，不能将单一分数当作全部资格。
* [WRIT 150、340](https://classes.usc.edu/term/20263/catalogue/program/WRIT/school/DRNS) 均为 4 学分单讲课，分别有 162、125 个有时刻班号，涉及 23、21 种星期时刻组合。公开分母合计 2,120、2,265。150 的 154 个班号分母为 13，[项目给出的上限](https://dornsife.usc.edu/the-writing-program/writing-150/)为 15。340 的 66820 分母为 20，超过[项目标示的 19](https://dornsife.usc.edu/the-writing-program/writing-340/)，保留冲突，不擅自截断。两门课的 D 图标无法还原第一周。[未标学期的许可名单](https://dornsife.usc.edu/the-writing-program/d-clearance/)列 10 个 340 班号，秋季仅对上 7 个。未匹配的 65302、65044、65301 未增加到供给。方向归属、校区和申请限制均待开课学期确认。
* [注册处课时政策](https://arr.usc.edu/section-scheduling/)允许其他组件补足讲课时数，4 学分课还可能提供缩减课时的说明。这里没有采用预留分钟、学分或时刻投影代替学生专注时长。

## 集中考试需另查

[注册处期末表](https://arr.usc.edu/final-exam-schedule/)秋季 Exceptions 29 条共 68 个课号，保留原数字和后缀，仅规范大小写和院系简称。67 个课号可在公开班表中找到，BUAD 311T 未对上。只发布课号级考试窗口，标准学期以外的适用性和具体考核形式需另查。未在集中考试名单中的课程没有在此推算常规期末。

12 月 9 日 14:00–16:00 包含 MATH 125、226、229。12 月 12 日 11:00–13:00 包含 CSCI 102、103、104、201。12 月 16 日 14:00–16:00 包含 CSCI 170、270。窗口相撞应申请调整，同日超过两场可申请调整。依据校方两周通知要求给出日期提示，结果不预设获批。集中考试不填入 TBA Quiz，亦不取代具体课程网站已列的考核。

## 离线复核

```python
from university.policies import usc_focus as f
windows = list(f.meetings("WRIT 340"))
rules = list(f.rule_cards("MATH 125"))
pairs = list(f.candidate_links("MATH 125", order_only=True))
report = f.exam_review(["CSCI 170", "CSCI 270", "WRIT 340"])
assert len(pairs) == 23 and report["unassessed"] == ["WRIT 340"]
```

`python -m university.policies.usc_focus` 输出上界与每组班号。 `python -m pytest university/policies/test_usc_focus.py -q` 验证逐组计算、半开区间冲突、许可边界与缺失。 `usc-focus-rules.json` 逐条附来源、版次、采集日期和适用范围，仅收录自主核对后的事实和中文摘要。院系指南未标学期时均按一般说明处理，不追认 2026 秋个体资格。未访问账号、教学平台、未公开教室或个人登记记录。


可选联网核对命令为 `python -m university.policies.usc_final_source`，仅比对上述 29 组。需 requests 和 beautifulsoup4，不写入网页或修改已发布文件。
