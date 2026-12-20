# Rice COMP 秋季保留名额

[COMP 公开列表](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=QUERY&p_term=202710&p_subj=COMP) 中 81 个周时刻明确的主班全部读取详情，另沿官方跨列关系核实 16 个班号。合计 101 个带日期时段、21 个一致的共享组。38 个主班的限制列表明列 Undergraduate。主班的 Section Enrolled 合计 2,041，逐班登记上限之和 4,646。分子是登记次数，分母可能重复包含共享资源。样本不足以验证可用席位或真实获配率。

2026-12-20 UTC 查询的 COMP 140 有四个班在页面明确标出 Fall Semester 2026 Matriculants 保留数量。每班公布上限都是 72。保留数是这个上限内的一部分。

| CRN | 保留名额 |
|---|---:|
| [12422](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12422) | 60 |
| [12423](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12423) | 59 |
| [12424](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12424) | 60 |
| [12425](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12425) | 60 |

学生是否属于此入学批次需要授权的入学记录证明。不得只根据学生年级推断。实际释放条件和时点未知，不能将差值视为实时空位。逐班登记数、保留人群的已用量和余量均不发布。其余班次的保留名额为空，不能自动视作零。

读取时优先使用 `from university.policies.rice_reservations import meetings` 后调用 `meetings()`，获得 [Rice 逐班详情](RICE_CASES.md) 的所有字段及本次补充的 `reserved` 与 `cohort`。其他集合没有经过此次保留字段核对。

```bash
python -m university.policies.rice_reservations
python -m pytest university/policies/test_rice_reservations.py -q
```

需要重采时先按照 [Rice 主表](RICE.md) 安装公开页面采集工具并准备新的时段缓存。下列示例中的版本日期改为实际查询日。汇总器先处理常规登记字段，补充器再逐项复核带有特殊保留标签的剩余班次。仅在全部主班覆盖且总量达到门槛时导出合计。

```bash
node university/policies/rice_sections.cjs tmp/rice-cache COMP
node university/policies/rice_sections.cjs tmp/rice-cache --linked COMP
python -m university.policies.rice_totals tmp/rice-cache COMP
python -m university.policies.rice_reservations --cache tmp/rice-cache/verified --dest tmp/rice-comp --version 2026-12-20
```
