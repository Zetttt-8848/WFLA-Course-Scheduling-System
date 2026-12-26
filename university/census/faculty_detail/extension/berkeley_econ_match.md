# Berkeley 经济系两个秋季的同号 001 讲授

从[2026 秋已核的 27 个本科级讲授](berkeley_econ_current.md)出发，固定院系、课程号、讲授类型及 001 班号，在 2025 秋公开 Class Search 详情中逐项找相同标识。两门从[历史讲授层](berkeley_econ_history.md)复用，其他 25 门的取数记录和原始摘要在[补充数据](berkeley_econ_match.json)。CCN 只在各自学期内识别，两个秋季无需相等。只有课号、班号、组件、学分和教学模式均可核对时才计算差额。未核实的 2025 详情保持未知，无法由指定页证明是否还有其他班、同等替代课或同课异号。

## 边界

- 讲授登记按每门课的人次记一次，讨论按独立组件保留。对应讨论表的计数不重复加入讲授登记。讨论时段匹配按周几、开始、恢复后的结束组成多重集合，逐个时段取两边出现次数的较小值再求和，未把同钟点推成同一个班或同一批学生。
- `weekly_component_minutes` 按正式预约时段求周分钟，讲授和讨论分别计入。另列 `enrolled_weekly_component_minutes` 限于至少一人登记的组件，重复地点的同一组件同一钟点不重复计入。两者均未乘学生数。课表预约分钟不等于教职员工工时、学生实到或获得的学分。
- [注册处课堂调配政策](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)对优先阶段有专门的每周申请小时条件，需要整个系或组的上年对应学期普通调配教室登记数据。本表只纳入匹配的部分课号，且无法逐一核准当年的教室管理归属。因此全系可申请时长、额外容量和审批资格均留空。

## 可比子集

20 门在两个学期均有相同课号、组件、班号、4 单位及线下模式。原讲授时段相同的有 8 门，教室集合相同的有 8 门，讨论班周时段含重数可匹配 109 个。两期有讨论面板的课均能逐门对平讲授和讨论登记数。两个学期的网页均是 2026 年 12 月 26 日取数，历史有效时间点未知。不能由此推出需求增长或同一批学生的变动。

|20 门 001|2025 秋|2026 秋|净差|
|---|---:|---:|---:|
|讲授登记人次|4,576|4,538|−38|
|讲授展示限额|4,621|4,718|+97|
|面板讨论班数|138|149|+11|
|周预约分钟，含讲授与面板讨论|15,990|16,410|+420|
|讲授登记乘课程单位|18,304|18,152|−152|

- [2025 秋 100B](https://classes.berkeley.edu/content/2025-fall-econ-100b-001-lec-001)和[2026 秋 100B](https://classes.berkeley.edu/content/2026-fall-econ-100b-001-lec-001)登记分别为 330 和 510，对应 11 个和 17 个关联讨论。ECON 151 则为 300 和 139。两个例子都只表示该 001 讲授的快照。
- [2025 秋 C110](https://classes.berkeley.edu/content/2025-fall-econ-c110-001-lec-001)未见关联面板，[2026 秋 C110](https://classes.berkeley.edu/content/2026-fall-econ-c110-001-lec-001)显示 12 个讨论。计算中面板班数由 0 到 12，预约分钟差为 +720，单这一项就大于全组净差。不能把未见关联面板解释为不存在其他教学。剔除此项后其余 19 门已显示的预约分钟净差为 −300。
- ECON 109、119、131、135、139、155、174 的相应 2025 公开地址返回 404。这七项的 2026 登记合计 893，未带入可比子集，也未在 2025 填零。与 4,538 合计恰好包含全部 5,431 个 2026 讲授登记人次。

`course_rows()` 返回 27 个目标，分开两个秋季和 `delta_2026_minus_2025`。未找到往期详情时，旧值和净差均为空。复查可用地址需 BeautifulSoup，参数 `--ccn` 使用 2026 年讲授编号，省略时重读全部 20 个已取得的历史讲授和附属面板。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_match check
python -B -m university.census.faculty_detail.extension.berkeley_econ_match replay --ccn 21878 --ccn 24702
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_match.py
```
