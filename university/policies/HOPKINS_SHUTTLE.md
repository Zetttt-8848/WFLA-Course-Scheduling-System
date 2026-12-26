# Johns Hopkins · 2026 秋季有方向的班车时刻核算

2026-12-26 从[交通处](https://jhfre.jhu.edu/ts/transportation/shuttle-services/)核对[秋季班车时刻表第 2 页](https://jhfre.jhu.edu/wp-content/uploads/UPDATED-Fall-2026-Homewood-Peabody-JHMI-Schedule.pdf#page=2)。只取工作日南行，从 Interfaith Center 8 号站往 Peabody Institute 13 号站。表列时刻是发车不得早于的时间点，非到站保证。北行起点在 JHMI，不能把其发车时刻当作在 Peabody 的上车时刻。

- 采用的工作日发车窗口为 07:30–11:00 和 12:00–18:00。上午时距从 6 分钟转为 10 分钟，下午 16 点后约为 7–8 分钟交替。原表第二栏的 PM 标题包含 11 点段，该段留待确认。其他时段与周末均不据此给出接驳结果。9 月 7 日、11 月 26 日、12 月 25 日、次年 1 月 1 日在表上明示停运。
- [校方双学位项目](https://apply.jhu.edu/academics/special-programs/peabody-double-degree-in-music-or-fine-arts/)给出的通常乘车时长为 10–20 分钟。此处作为情景范围。到首站、候车、到末站再到教室分别计时。步行与到站余量由调用方直接指定，实际教室、班车延误、拥挤和个体行走时间不明。
- 例如假设 9 月 8 日 09:50 结束，10:15 下一节，前后各 5 分钟步行与上车余量。09:55 到站，按表 10:00 发车。含乘程和末段后，余量从慢端的 −10 到快端的 0 分钟。25 分钟的课间隔不足以覆盖全部常见乘车时间。此为演示，未确认真实学生要走该路线。

```python
from university.policies.hopkins_shuttle import handoff
result = handoff("2026-09-08","09:50","10:15",to_stop=5,from_stop=5)
assert result["slack_minutes"] == [-10,0]
assert result["verified_feasibility"] is None
```

`below_typical`、`within_typical`、`covers_typical` 表示在假设按时发车时，剩余乘车预算与校方典型时长的关系。`outside_subset` 是超出已读取范围，`no_service` 为明示停运。不得把两者混同。`review(left,right,...)` 仅比较两个已指定班别的共同候选日、先后次序明确的南行腿。反方向、时间交叠、补课日和未见时刻须另查。没有返回值也不能推断无通勤问题。

```text
python -m university.policies.hopkins_shuttle
python -m pytest university/policies/test_hopkins_shuttle.py -q
```
