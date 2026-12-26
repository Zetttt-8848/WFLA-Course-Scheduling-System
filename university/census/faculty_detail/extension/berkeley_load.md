# Berkeley EECS 教学工作量 · Heaven Point Formula

校系[官方公式](https://eecs.berkeley.edu/resources/faculty-staff/academic-personnel/heaven-point/)列出 1981 年通过、1982、1990、2004 年修订。页面未注明特定学年是否仍完全按这套办法核算。以下只实现该公开版本的常规非研讨课计算。点数用于年度工作量记账，不能直接转为可上课的星期、可新开班数或教师可授科目。

## 登记量与各种额度

单讲课起算值为 (每周讲授小时 + 实验调整) × 权重。无指定讲授时段时按 0.75 小时。实验调整为 0.35，多班只加一次。单课额度上限 8。注册处最终成绩名单人数为 N，跨列须先核合并人数，春季还允许用第五周人数。公开的 Class Search 截面不能替代该名单。

|N 的整数范围|本科权重|研究生权重|
|---|---|---|
|0|0|未写明|
|1–4|0|N/5|
|5|0|未写明|
|6–9|N/10|1|
|10|未写明|1|
|11–30|1|1|
|31 以上|1 + (N−30)/200|1 + (N−30)/200|

程序按原文不等式保留不明确的端点。授课份额按工作比例分配，无额外信息时平分。若是超过 100 人的本科课且所有共同教学者参加每次讲课，整门课额度乘 4/3 后平分。同一教师重复等长班次，先按所有报名者合并计算，再按每个额外班次讲授小时的 0.6 追加。共同教学和重复班次同时出现、追加和上限的应用顺序会改变答案、或大班全员出席情况不明时返回待核状态。没有另给普通讨论、实验实授、首次开课或行政任职自动增加额外点数。

通常全职 faculty 年额度 8，lecturer 为 18。核准的研究或产业休假按比例减少，整学年 sabbatical 时额度为 0。个人合同、部分学期学术假和书面批准的其他例外需另查。本模块不掌握这些记录。

## 可复跑的仿真对照

`enrollment_proxies()` 使用[本批 2026 秋 EECS 班号快照](berkeley_eecs.md)的 15 个讲课班。假设一个讲课对应一位教师，本地时刻 :59 结束按小时名义长度换算，十五个班均折合每周三小时。分别将网页登记数作为假设 N 计算有实验或无实验的两个情景，保留网页是否存在实验关联项。假定未标出的其他跨列不影响 N。既有院系表标出的 COMPSCI C182、189、289A 对应本研版本，合并人数未确认，三个班均留空。

十二个可演算情景中，61A、61B、61C、70、188 即使不加实验也达到单课 8 点上限。这只展示代入假设的敏感性，`evidence_type` 为 `public_simulation`。不汇总为系所实际负荷，也不作为教授可用性证明。

`weight(level, n)` 和 `annual_quota(role, ...)` 用有理数。`course_points(...)` 返回分数形式的总量和分摊，遇未决条件则返回 null 及原因。只适用于已确认是单独课程或已核完整合并人数的输入。有校外或跨列人数疑问时明确传入 `cross_list_total_confirmed=False`。实际工作量和可用性字段始终为空。`progress_rows()` 只记原始公式。联网复核需要 BeautifulSoup。

```
python -B -m university.census.faculty_detail.extension.berkeley_load check
python -B -m university.census.faculty_detail.extension.berkeley_load replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_load.py -q
```
