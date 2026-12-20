# 校区转场证据

`travel.json` 保存 11 校 14 条官方通勤建议、乘车估计或步行示例，版本为 2026-12-20。各条含方向、模式、时间范围（分钟）、适用背景、来源链接和版次。短时估计与较慢情形并存，不擅自平均或选用较短值。未标适用学年的页面和较早手册都有标注。

```bash
python -m university.policies.travel --school umich.edu --origin "North Campus" --destination "Central Campus" --gap 20
python -m university.policies.travel --school usc.edu --origin "University Park" --destination "Health Sciences" --gap 35
python -m pytest university/policies/test_travel.py -q
```

`from university.policies.travel import routes, review`。路线匹配使用原文地点名。双向只用于明确往返或两地之间的表述。方向不匹配、没有证据时返回空列表，不能视作时间为零。比较 `below` 表示低于引文较短值，`within` 表示达到较短值但低于较长值，`at_or_above` 表示达到较长值。单一估时按同一数值比较。正的 `gap_to_upper_minutes` 是空档减去参考上端的差额。

例如 [Michigan LSA](https://lsa.umich.edu/advising/plan-your-time-at-michigan/orientation/orientation-faqs.html) 建议跨 North 与 Central Campus 预留 30 分钟，[排课政策](https://provost.umich.edu/wp-content/uploads/2022/06/ClassClassroomSchedulingPolicy.pdf) 没有规定两校区必须为此错开开课。[USC Transportation](https://transnet.usc.edu/index.php/faqs/?faq_category=12) 和 [Chan 项目](https://chan.usc.edu/students/entry-level-otd) 对巴士时间的估计不同，35 分钟空档会得到两条不同提示。保留分歧，更利于逐次核对。

所有记录仅供人工复核和明确标注的情景分析。`verified_feasibility` 始终为空。实际排课还应查验出入教室、道路施工、候车、无障碍通行、人员移动条件和具体日期班次。发车间隔不可直接代替乘车时间，常规课间距也不能证明跨校区足够。
