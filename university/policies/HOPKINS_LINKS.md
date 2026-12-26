# Johns Hopkins · 秋季计算机与交叉课号复核

2026-12-26 手工对照[计算机系 2026 秋课程表](https://www.cs.jhu.edu/fall26/)的课程号、限制、时刻、划线与分母，以及[全校公开检索](HOPKINS.md)的本科层次。没有访问学校要求登录的日历或 SIS。每个登记键带两个页面链接及检索序号。未改写旧检索、[首批低阶课程核验](HOPKINS_CS.md)或已完成的实验。

## 覆盖与冲突

- 本次含低阶检索第 969–992 行、高阶 759–815、71 与 835 行。合计 55 个课号、83 个登记键、92 个时段。系表单班未印班别时标记 `single_section_candidate`，只对比该课唯一候选。12 小时时刻由检索明示的 AM/PM 对照，系表注明缺结束时默认 50 分钟。未见两者周时刻相抵。连同已划线条目核原时段，仅用于比对。开课日期与位置仍以各自学校检索项为准。
- [低阶第 34 页](https://courses.jhu.edu/?page=34&levels=Lower+Level+Undergraduate&terms=Fall+2026)中 EN.601.280 的 01 仍列名义限额 39，系表明确取消并划线。02 在另一时刻，未发现准许自动改班的依据。EN.601.104 的 04 与 EN.601.464 的 02 只见整行划线，分别保留检索值 19 和 8，不能写成确定取消。修改过的数值与整行划线分开，例如 EN.601.464 的 01 应用 55 核对，原数值 50 划线。
- 82 项可比的分母中 19 项不同，其中 2 项为已知 EN.601.226，17 项新见。原值在 `search_limit` 和 `department_limit`。冲突既有检索低于系表，也有检索高于系表。如 EN.601.460 在检索为 13、系表为 10。不能一律采用较大的值。两个来源都没有证实个人实际注册资格和余位。
- [EN.601.485 的 01](https://courses.jhu.edu/?page=27&levels=Upper+Level+Undergraduate&terms=Fall+2026)与 [AS.050.375 的 01](https://courses.jhu.edu/?page=3&levels=Upper+Level+Undergraduate&terms=Fall+2026)同为周二、四 09:00–10:15，Homewood，8 月 31 日至 12 月 11 日。系表在 485 和 685 两处列明四个同列课号，另两个是 EN.601.685 和 AS.050.675。485 在检索为 8，系表为 15。375 在检索为 5，CS 系表没给独立限额。系表另有 685 的 40，并在 485、685 条目中共同标注总数 68。不能依差额分配给其他课号、确认实际共享名额或假定本科可占用研究生席位。
- 以上理由有重叠。83 项中有 23 项要复核，`review_fields` 隔离取消、整行划线、分母不同和同列池未核实。与原来 1,797 个通过筛查的键相交 20 个，均在 Homewood。若全部隔离，剩 1,777 个键。原先这 20 个分母的算术和为 316，不能解释为失去 316 个独立位置或 316 人。其他课号未全面复查。

## 联列与资格

`credit_at_most_one` 仅记录 41 组逐条写明只能获一份学分的课号。`same_content` 对应系表 664、682 明说与本科 464、482 同一课程内容。`co_listed` 仅保存前述四号同列证据。不会按课号差值、同教师或同一时段推断合课。具体例子是 EN.601.315 与 415 同时开、学分互斥，仍没有证据可直接合并其席位。EN.601.487 的 `barred_after` 单向记录已修 787 后不能再修 487。`selected_prerequisites` 仅为部分先修，外层全部满足，每个内层元组可任选一项。未核完整等效转换、已修记录和豁免。

`initial_audience` 保留系表各行面向群体。CS、CE 等主修与辅修分开，`CS_unspecified` 为未细分的 CS，`KSAS_and_instructor_approval` 须同时满足两项。EN.660.410 只因系表标为可作 CS other 学分纳入核对，条件为 CS 主修且就读大三或大四，或获教师许可。EN.601.490 的 01 和 02 同一时段，前者面向 CS 主辅修，后者要求 KSAS 及教师许可，03 则在周一且面向 CS 主修。全系说明称多数本科的初始限制在注册第二周结束时解除，不能套用于所有条目。104、124 明写不解除。系表提及但两层检索未匹配的 EN.601.469、483 不生成替代键，也不据此宣布取消。未按课程号推断学生年级。

## 使用与复核

```python
from university.policies import hopkins, hopkins_links as links
cards = links.annotations()
print(cards["EN.601.280", "01"]["explicit_cancel"])
rows = list(hopkins.sections("tmp/policies/jhu-review"))
links.verify(rows)
screened = [r for r in rows if not r["review_fields"]]
sensitivity = [r for r in screened
               if not cards.get((r["course"],r["section"]),{}).get("review_fields")]
```

执行 `python -m university.policies.hopkins_links` 与 `python -m pytest university/policies/test_hopkins_links.py -q` 可复核静态核验卡。按[公开检索步骤](HOPKINS.md)设置 `WFLA_JHU_OBSERVATIONS` 后会增加全页比对。样本中有缺漏、重复、限额、时刻或同列日期地点变化时会拒绝按旧版复算。
