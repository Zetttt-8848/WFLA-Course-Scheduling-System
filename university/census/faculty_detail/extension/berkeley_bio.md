# UC Berkeley 2026 春 · 讲课与关联班注册数逐层核对

本批只用校方 [BIOLOGY 1A 讲课页](https://classes.berkeley.edu/content/2026-spring-biology-1a-001-lec-001)、[BIOLOGY 1AL 讲课页](https://classes.berkeley.edu/content/2026-spring-biology-1al-001-lec-001)及其关联班。网页于 2026-12-26 重读，记录的是页面显示的历史状态。两个讲课页的招生说明均标明已经关闭，正数空位不表示仍可选课。人数是各班登记汇总，无法区分本科、研究生或其他个别身份。

|注册层级|班号或班数|网页已登记|网页上限|网页剩余|候补上限|
|---|---:|---:|---:|---:|---:|
|1A 讲课|21727|808|810|2|0|
|[1A 关联讨论](https://classes.berkeley.edu/sections/associated/502067)|27 班|808|810|2|100|
|1AL 讲课|21754|671|672|1|0|
|[1AL 关联实验](https://classes.berkeley.edu/sections/associated/502098)|24 班|671|0|−671|96|

每个讲课的关联班总人数均与主班完全对齐。不得将讲课与关联班重复相加。全部 24 个实验的网页上限为 0、剩余为负。逐行校验的算式是已登记加剩余等于网页上限。第二来源[实验 313](https://classes.berkeley.edu/content/2026-spring-biology-1al-313-lab-313)也显示 27 人、上限 0、剩余 −27。原因未公布，不能把 0 当成房间或可教学的上限，不能按 672 除以班数回填。53 个班号的候补人数均为 0。

## 日历、负荷与共修方向

- 两个讲课及独立读取的[讨论 201](https://classes.berkeley.edu/content/2026-spring-biology-1a-201-dis-201)均列 1 月 20 日至 5 月 8 日。实验 313 列 1 月 26 日至 4 月 24 日。其余 49 个关联班有星期、房间、时刻，关联面板未给具体日期，保持 null。保留原有 :29 和 :59 等结束分钟。两个时段的相交仅按同周半开区间检查，不推断节假日、实际通勤或师资空闲。
- 1A 为 3 学分，通常每周课堂讲授 3 小时、讨论 1 小时、课外 5 小时。1AL 为 2 学分，讲授 1.5、实验 3、课外 1.5 小时。工作量按课程计一次。两门均需到场，1AL 1 月 26 至 30 日第一周实验出勤是保留注册的条件。1A 的两次期中考试占通常讲课时段，另列期末。1AL 列 3 月 18 日、4 月 29 日各晚间两小时考试，不占通常讲课时段。
- 1A 单修不要求同时选 1AL。1AL 要求已先修读或同期正式登记 1A，候补不够。校方课程页列相同普通化学准备要求，适用考试及最低标准见 JSON。初始席位优先在读第 3–8 学期，第 1–2 学期学生至 1 月 25 日含当日仍不能获配。1 月 26 日后这一限制解除，不能由此推定空余。
- 两门同时选时，仅两类关联班的笛卡尔积有 27 × 24 = 648 种，其中 27 种存在周内时钟重叠。没有同一学生的关联班组合，不能据此计算冲突人数或可行率。假定每人在每门至多登记一次，则两门共有学生上限是 671，实际交集未知。不因总数不同而推断哪 137 人没有修实验。

本期规则以 2026 春讲课页 Class Notes 为准。另查[学院更新于 2026-12-08 的 2027 春说明](https://mcb.berkeley.edu/courses/bio1a/enroll/index.html)指出共修政策自 2025-06-09 调整，且新一期的预留席位日期与此前不同。该页仅作为时间差异的补充证据，没有把下一期门槛套用到本期。

## 接口与复核

`berkeley_sections.py` 读取公开课程页的 Associated Sections。网页在该面板按 `data-section-id` 加载同站的 `/sections/associated/{id}` HTML。程序仅读取网页展示的课程、时间及汇总字段，未使用个人标识，也不运行网页脚本。每份选取记录的地址、日期、原始摘要、选定字段摘要在 `berkeley_bio.json` 的 `sources` 内，对应 `facts` 同名键。关联班按注册号码排序。联网复核读两个讲课、两个面板、两个关联班共六项。需 BeautifulSoup。

- `class_rows()` 共 53 行。班号 `class_number` 与上级讲课班号 `parent_number` 均为字符串。日期与时刻位于 `meetings`，R 为周四。分钟值从本地午夜起算。`limit` 与 `open` 是网页原数，`effective_capacity` 保留未知。
- `linked_options()` 列 51 个讲课与其关联班的候选组合。父班共享，不能按候选数倍增讲课资源。跨课程交集未知。
- `registration_checks()` 只核 2026 年 1 月至 5 月 8 日的部分先修与优先限制。需传入已认定的化学条件，课程抵免、授权、申请期是否开放另查。没有触发某条阻断条件不表示能注册。输出 `registration_authorized` 始终为 null。
- `progress_rows()` 仅列一条学期参考记录，没有学生分配分母和达标率。

```
python -B -m university.census.faculty_detail.extension.berkeley_bio check
python -B -m university.census.faculty_detail.extension.berkeley_bio replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_bio.py -q
```
