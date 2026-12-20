# Brown CS 秋季班额与课程日历

2026-12-20 读取[计算机科学系 2026 秋季时刻表](https://cs.brown.edu/courses/sched/fall/)的全部 116 个星期位置。去重后有 57 个课程详情链接，逐页核对 Fall 2026 表格的星期、时刻、CRN 和 Max Seats。57 个不同 CRN 均有时间，所有详情与周表的星期、钟点显示一致。上下午采用详情页的明确标记。没有公开固定星期的课、另设实验班、其他院系及未列入此表的课程都不在分母内。

| 观察 | 数量 | 含义 |
|---|---:|---|
| 本科号段 | 11 | 0001–0999 |
| 本研双层次号段 | 31 | 1000–1999 |
| 研究生号段 | 15 | 2000–2999 |
| 有公开班额 | 48 | 含 33 个本科或双层次号段 |
| 另有 Full 字样 | 13 | 记录页面状态，不能还原实时席位 |

按[注册处课程编号说明](https://registrar.brown.edu/students/course-enrollment/courses)判断层次。个别研究生号段课程可能计入本科生所需总课数，不能仅凭课号断言个人资格。[系内注册说明](https://cs.brown.edu/courses/enrolling/)在 2026-04-12 更新。秋季预注册时有意调低班额，为新生和入学研究生保留空间。详情字段的生效阶段没有逐班证实。不能用 48 个分母外推最终容量，不能把缺失的 9 个视为不限额，也不能把没有 Full 标记的班视为有空位。

## 日期与联选

- [CSCI 0111E 课程表](https://cs.brown.edu/courses/csci0111e/fall26/lectures.html)逐次列出 35 个日期，为 9 月 9 日至 12 月 4 日，MWF 10:00–10:50，CIT 368。按[校历](https://bulletin.brown.edu/academic-calendar/)允许的最晚授课日套用周时段会得到 38 次，比该页多出 12 月 7、9、11 日，恰在可选阅读期内。这项对照不能推定其他课程全部停课。
- [课程要求](https://cs.brown.edu/courses/csci0111e/fall26/resources/syllabus.html)包括申请、随机分配入选通知及 24 小时接受期限。每周一次面授实验课，120 分钟。[实验页](https://cs.brown.edu/courses/csci0111e/fall26/labs.html)列 11 周、21 个日期。最后一周只有周三，其他周列周三及周四。不知道实验班的具体时间和个人分配。18–24 为教学组织中的小班规模描述，不能用作实际可注册人数。
- [CSCI 0111](https://cs111-docs.cs.brown.edu/s/syllabus-f26)本季取消异步 S02，常规情形使用 S01，实验班另选。与 CSCI 0111E 在相同时间授课，CRN 分别为 13666 与 16127。没有证据将它们并成一个班或一个席位池。
- [CSCI 0190](https://cs.brown.edu/courses/info/csci0190/)要求暑期安置。依据[本季先修变动](https://cs.brown.edu/courses/enrolling/)，本科生修读 1010 或 1570 时，0500 可由已修完另一个目标课的记录替代。未将例外放宽为同修。研究生保留豁免核查。

## 重放

```bash
python -m university.policies.brown
python -m pytest university/policies/test_brown.py -q
```

```python
from university.policies.brown import meetings, lecture_check, review, progress_rows
print(lecture_check()["only_calendar"])
print(review("CSCI1010", level="undergraduate", completed=["CSCI1570"]))
print(list(progress_rows()))
```

[逐班事实](brown-fall.json)与[人工核查的规则](brown-rules.json)分开保存。使用 `python -m university.policies.brown_source 新目录` 后于同日执行 `python -m university.policies.brown_source 新目录 --pack 新文件.json` 可复采课表与教学日期，需 requests 和 beautifulsoup4。先核对学期、数据页、异常项与政策变化再生成新版本。未读取私人日历、个人课表或成绩。
