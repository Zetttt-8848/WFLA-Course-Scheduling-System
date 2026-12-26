# Berkeley 2026 秋经济系公开班次登记对照

从[校方院系表的 P61 投影](../../../policies/BERKELEY_ECON.md)筛出 206 个明列本科级 CCN。保留 27 个讲授和 173 个讨论，另 5 个 GRP 和 1 个 IND 排除。按原课表终端课程名定位 [Class Search](https://classes.berkeley.edu/content/2026-fall-econ-100a-001-lec-001) 公共详情，另读 21 份网页显示的 [Associated Sections](https://classes.berkeley.edu/sections/associated/518144)。[主数据](berkeley_econ_current.json)以 CCN 标识，同课号只取经济系一侧。200 个 CCN 全部核对学期、课号、班号、组件、星期、钟点和地点，逐一相符。讲授学分也与系表逐项核对。未取用户、个人身份、名单或受限页面。

## 何时、谁、什么量

主表请求开始于 2026-12-26 05:01:58 UTC，结束于 05:04:44 UTC。每个讲授页、每份讨论面板和三个异常讨论的独立课页分别存取数窗口、官方地址、原始摘要和选值摘要。网页实际统计时刻与更新时差未发布，保留空值。各请求有先后，不能声称来自同一瞬时快照，更不能把课程的起止日期当作登记数据更新时间。

|组件|登记人次|展示限额和|带符号空位和|当前候补|候补限额和|
|---|---:|---:|---:|---:|---:|
|27 个讲授|5,431|5,765|334|0|1,851|
|173 个讨论|4,507|4,795|288|0|1,740|

- 21 门的讨论登记和与讲授逐门相等。其他 6 门未见讨论，实际联选要求仍可能另有条件。讨论不重复计入讲授。讲授登记乘所列课程单位之和为 21,589，不能当作已获得学分、正式学生学分时报告或独立学生数。课程标为本科级无法推断所有选课者均属本科。
- 对 38 个已有 P61 早期公开索引的本科班，十个展示上限改变，候补限额均未变。例如 [140](https://classes.berkeley.edu/content/2026-fall-econ-140-001-lec-001) 从 480 到 510，已登记 489。[155A](https://classes.berkeley.edu/content/2026-fall-econ-155a-001-lec-001) 从 50 到 75，已登记 63。两次有效改动日期未知。
- 讨论限额和减讲授限额在 C3、141、155A、174、C181 依次为 +19、−1、−1、+3、+3。每个班的展示空位都等于限额减登记，但 [C3 讲授](https://classes.berkeley.edu/content/2026-fall-econ-c3-001-lec-001) 为 −3，另三个讨论为负。[补读文件](berkeley_econ_checks.json)独立复核 21916、24302、21860，均与面板一致。讲授和这三个讨论有自身起止日期，余下 170 个讨论没有面板日期。不可复制讲授日期。
- [119](https://classes.berkeley.edu/content/2026-fall-econ-119-001-lec-001) 和 [165](https://classes.berkeley.edu/content/2026-fall-econ-165-001-lec-001) 限额各 225，比 P61 对应室容 222 高 3，登记分别为 187、215。[100A 讨论 104](https://classes.berkeley.edu/content/2026-fall-econ-100a-104-dis-104) 登记 31，对应限额和名义室容均为 30。共 191 个 CCN 有 P61 名义室容。原指标分别保留，不能推断真实到场超额、物理安全容量或任何人可以加选。

## 重读

`class_rows()` 返回 200 个 CCN，`displayed` 中 limit、enrolled、open、waitlisted、waitlist_limit 均按原页存值，保留不同日期和来源。`course_rows()` 给出 27 个主课和从属 CCN 汇总差额。`progress_rows()` 只记一期公开证据。公开页面重读串行限速，需 BeautifulSoup。直接按各页授权条件读取，若遇访问拒绝应停止。此次取得全部 51 份公开响应后，另外复跑了下列三门的讲授页、所附讨论面板及关联的 21860 独立课页，七个原始摘要一致。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_current check
python -B -m university.census.faculty_detail.extension.berkeley_econ_current replay --lecture 21898 --lecture 21900 --lecture 21852
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_current.py
```

移除全部 `--lecture` 筛选即可重读完整选择，若当天数据变化，会报差异并保留冻结数据。
