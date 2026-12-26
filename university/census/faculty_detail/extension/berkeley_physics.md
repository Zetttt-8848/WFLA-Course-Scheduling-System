# Berkeley 物理 · 2026 秋本科基础课的成套登记

只核对下表八个讲课及其 Associated Sections。每班人数均为校方 Class Search 页面显示的历史登记数，提取日见 JSON。无法区分选课人身份、专业、所在学期或同期其他课程。三类人次各自合计，禁止横向相加。

|课程|讲课班号|讲课登记 / 网页上限|实验班数|实验登记|讨论登记|
|---|---|---:|---:|---:|---:|
|[PHYSICS 7A 001](https://classes.berkeley.edu/content/2026-fall-physics-7a-001-lec-001)|23031|347 / 376|8|347|347|
|[PHYSICS 7A 002](https://classes.berkeley.edu/content/2026-fall-physics-7a-002-lec-002)|23348|188 / 188|4|188|188|
|[PHYSICS 7B 001](https://classes.berkeley.edu/content/2026-fall-physics-7b-001-lec-001)|22957|187 / 188|4|187|187|
|[PHYSICS 7B 002](https://classes.berkeley.edu/content/2026-fall-physics-7b-002-lec-002)|22958|429 / 517|11|429|429|
|[PHYSICS 8A 001](https://classes.berkeley.edu/content/2026-fall-physics-8a-001-lec-001)|23000|345 / 376|8|345|345|
|[PHYSICS 8A 002](https://classes.berkeley.edu/content/2026-fall-physics-8a-002-lec-002)|23001|436 / 470|10|436|436|
|[PHYSICS 8B 001](https://classes.berkeley.edu/content/2026-fall-physics-8b-001-lec-001)|22932|139 / 141|3|139|139|
|[PHYSICS 8B 002](https://classes.berkeley.edu/content/2026-fall-physics-8b-002-lec-002)|23349|256 / 282|6|256|256|
|本样本|8 讲课|2,327 / 2,538|54|2,327|2,327|

## 规则与不确定性

各讲课当季 Class Notes 均要求选 LAB，系统自动附上对应 DIS 与 LEC。错搭、重复选择以及直接选择讲课或讨论均会出错。候补无法按正式登记处理。前两周未参加讨论及实验者可能被退课。不得随意更换班次。

四门课以 LAB 104A、DIS 104B、LEC 001 为例。四个样例实验合计 186 人次。其余 50 对采用相同三位数字加 A/B 的**外推**，逐组核对登记数、上限、所属讲课、周内时段。每组计 4 学分，各讲课只占一次资源。对应的两个小班即使人数相等，也没有公开的学生级配对证书。不得据此追溯个人，或声称实际跨课组合已知。

[物理系通用 FAQ](https://physics.berkeley.edu/academics/enrollment) 的 Lower Division Physics Course Enrollment 段未限定本学期，描述先选讲课、实验和讨论号码可不相同。它与上述具体班次的 2026 秋说明不一致，故本批仅以当季讲课页为准。跨期需重新查证。另有个别讲课的候补文字复用别课名称，不据此推导跨课关联。

## 日期、房间与容量

116 个班逐个独立读取主页面。108 个子班逐一与上层关联面板比对班号、组件、星期、时间、房间、授课方式和五项注册数值。网页列示范围均为 2026-08-26 至 12-11，包含复习周，不能视为每周实际见面。星期用 MTWRFSU，时刻按本地午夜分钟保留网页值。每个讲课另抽取两次晚间考试，区分明确写有暂定的考试。没有据此推断监考人或实际出席。

有 24 个实验班缺少房间。其余在本批内没有同一房间的周时刻交叠，未核查批外占用。7A 的 Hours & Workload 将讨论列为每周 1 小时，而课表中讨论段长度为 119 分钟，两个口径都保留。8A 002 的 LAB 候补上限合计少于讲课上限 7，保留各层差异。不得把网页上限当物理容量或当前余量。

## 使用与审计

- `class_rows()` 按唯一班号返回 116 个公开班，讲课引用见 `lecture_number`。主班与小班不能作为独立课程重复计分。人数、上限、剩余、候补、候补上限分别为 `enrolled`、`limit`、`open`、`waitlisted`、`waitlist_limit`。
- `conditional_bundles()` 列 54 个条件模型组。每组按实验登记数给定匿名请求量，仅供 `public_simulation`。上层资源须按班号去重。`mapping_basis` 区分显式例子与编号外推。
- `progress_rows()` 仅记原始注册边际，证据为 `real_partial`、状态为 `reference_only`。不产生全校分母或达标率。
- JSON 内 `facts` 与 `sources` 一一对应，保存 116 个网页与 8 个公开面板的地址和摘要。每个子班主页面同时独立给出日期。联网复核一次需重读 124 项，串行并间隔 0.9 秒，需 BeautifulSoup。日常推荐离线检查。

```
python -B -m university.census.faculty_detail.extension.berkeley_physics check
python -B -m university.census.faculty_detail.extension.berkeley_physics replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_physics.py -q
```
