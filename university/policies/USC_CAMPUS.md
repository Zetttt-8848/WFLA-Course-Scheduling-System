# USC 秋季全项目索引复核

2026-12-20 用 [Fall 2026 课程目录](https://classes.usc.edu/term/20263/catalogue/program)检索公开页面。范围按目录中 26 个 school 代码与 244 组 school × program 而定，项目代码共 243 个，ANAT 在两个学院分别列出。这里的“校级”指目录的遍历范围。它混合校区、教学模式和年级，不是本科全部开课数或学生实际可选班数。

## 来源与分母

[初版](USC.md) 19 个项目及所有数据哈希保持不变。校级版复用它们，另有[新清单](usc-fall/manifest-campus.json)和[页面核查记录](usc-campus-review.json)。每个成功页面保留原始项目链接、最终显示链接和 UTC 时间。不同项目并非同一时刻取样。

| 244 个学院与项目组合 | 数量 |
|---|---:|
| 有列示班号 | 219 |
| 明示 No Courses | 25 |
| 记录有失败尝试且仍未核实 | 0 |
| 未核查 | 0 |
| 曾记录失败，后续已复核，包含在前两项中 | 9 |

- observed 要求有课程标题和真实班号。no_courses 必须在该项目链接和学期页面上看到明确的 No Courses。临时加载框、请求超时或未读页面不能作为零开课证据。
- attempt_failed 指在改进采集器记录尝试后仍未核实的页。not_reviewed 指无记录。采集器改进前的尝试没有逐项日志。若重新核实成功，保留失败记录及后来取得的证据。logged_attempts 只列这类失败，不能用于推断访问次数。
- [校方课程分类](https://arr.usc.edu/registration-services/)依据首位数明确 100–499 本科年级、500–799 研究生年级、0 字头预备课。400 段可能供研究生计分。其他号段没有套用推断。graduate_band_only 表示本页有班的全部课号均落在研究生年级号段，不能据此判断全部本科生都无权修读。未知或没有课程页面的情况与这种分类分开。

| 有班项目的课号组成 | 数量 |
|---|---:|
| 全部为本科年级课号 | 32 |
| 含本科年级及其他课号 | 106 |
| 全部为研究生年级课号 | 75 |
| 其他或含未明确分类且不含本科年级课号 | 6 |

## 一条登记号和多个课号

| 公开课表口径 | 数量 |
|---|---:|
| 有班的课程面板 | 4835 |
| 班次列示行 | 9990 |
| 唯一五位班号 | 9630 |
| 多次列示的班号 | 333 |
| 对应多个课号的班号 | 333 |
| 同号时刻、学分、组件或分母冲突 | 0 |
| 可读登记分母的不同班号 | 9630 |
| 可提供页内登记总计的项目 | 162 |
| 可见 D-clearance 图标的班号 | 6276 |
| 同号图标不一致 | 0 |
| 需登录才可见地点的班号 | 9630 |
| 含本科号段的班号 | 5179 |
| 时刻齐全的班号 / 拆分时段 | 7220 / 7362 |
| 含本科号段且时刻齐全的班号 / 拆分时段 | 4578 / 4639 |
| 仅 TBA / 仅星期加 TBA / 部分 TBA | 2237 / 57 / 63 |
| 空时刻 / 其他待核时间 | 53 / 0 |

按学期与五位班号去重，只在组件、时刻、学分和公开分母一致时保留同号字段。课程组别仍用学院、项目、页内顺序定位。每条身份记录列出全部来源、课程路径、原表行号、可见 D-clearance 图标和课号层次。同一编号出现多次只用一个时间集合。跨列同号不等于已证实共享名额，亦不证明能够跨专业计分。若目标课号不存在或有多组，交集和差集留空。不得将各课号的名义班额直接相加。

例如 48096 在七个课程代码下出现。EALC 399 和 EASC 399 都有 KSI 399 标记，但没有找到该目标课程的独立面板。以下比较从每一个明列其他课号的面板出发。双向引用可能对应两行，因此不能据此计合开组数或名额。

| 公开括号内课号与目标课号的班号集合对比 | 面板数 |
|---|---:|
| 集合完全相同 | 188 |
| 部分重合 | 0 |
| 没有交集 | 0 |
| 未在本次项目列表找到目标面板 | 2 |
| 目标有多个面板 | 0 |

- 含本科号段的计数按实际列出同一编号的课号判断。只出现在括号内而没有对应班号的名称不能用于证明该编号有本科层次记录。
- fixed 须全部时段都明确。部分时段可读时保留已知时间，并把未知时段留空。例如 MPGU 153 的 45150 同时出现星期二时刻与独立的 TBA，不能仅取星期二用于冲突检查。默认时段查询剔除整个班号，显式传入 fixed_only=False 可审核缺口。
- 完整时刻不代表每一周都上课。尤其 [CSCI、EE 的测验与教室核验](USC_CASES.md)单列实际公布的考试日期和计划。未把教学日历套用至没有具体学期代码的班。没有从登录提示猜测教室，也没有认定教室可调度。
- 公开分母是页面登记分母。分子只在同一个项目页至少 10 个可读班号、合计不少于 10 条登记和至少 10 个分母名额时形成项目汇总。项目间存在重复编号，不能合计为全校人数、学生数或剩余座位。未保存逐班分子、个人记录、教师资料或课程说明。

## 同步的跨校索引

[campus 版](evidence_union-campus.json)沿用[工程版结构和去重说明](EVIDENCE_UNION.md)，共 94 个来源组。41 所学校各一个主要参考，另有 41 组初版示例、5 组历史版本、6 组补充和 1 组访客背景。41 所学校的主要参考均有可读时间，32 所有与时间相连的本科层次证据，33 所有可去重的主参考键。七校有多份可比资料。每校的来源分母和本科依据仍不同。

- USC 以校级目录为主参考，初版 1,436 个班号保留在 earlier，全部可与本版匹配。四门课程的补充资料仍独立显示。不能相加。
- [UC San Diego](SAN_DIEGO.md)以三个讲课班的时刻和日期核对为主参考。原始本科更新表仍是补充，46 行中 45 行可识别完整课号和班别，3 个与主参考重合。缺班别的 CSE-090 不进入标识并集。三门课的上限均为目标值。
- campus 采用额外的 UCSD 信息，不会修改默认工程版的 92 组资料。选用 campus 不会增加任何学校的真实注册结果。

## 离线复核

```bash
python -m university.policies.usc --edition campus
python -m university.policies.usc_campus
python -m university.policies.usc_campus --program ANAT
python -m university.policies.usc_campus --section 30406
python -m university.policies.usc_campus --alias "EE 608"
python -m university.policies.usc_campus --course "CSCI 103"
python -m university.policies.evidence_union --edition campus --check
python -m unittest university.policies.test_usc_campus
```

```python
from university.policies import usc, usc_campus as campus
print([p for p in campus.programs() if p["program"] == "CSCI"])
rows = [r for r in campus.meetings(ug_band=True) if "CSCI 103" in r["courses"]]
print([r["section"] for r in rows])
print([c for c in usc.courses("campus") if c["course"] == "CSCI 103"])
print([r for r in campus.alias_checks() if r["course"] == "BME 608"])
```

usc.sections("campus") 逐条返回原始列示行，usc.courses("campus") 按项目和页面顺序返回候选组件池。campus.identities() 按五位编号去重。campus.meetings() 将同一编号的多段时刻逐行输出，必须按 section 保持原子组合，不按行累加容量。这些接口均不承诺授权或实际可用资源。

## 公开页面复采

复采只在校方当前允许自动访问时进行。扩展采集器需外部 Playwright 和 Chromium，离线查询与测试只用 Python 标准库。只访问公开目录及其可见链接，不登录、不取隐藏注册数据，停顿至少五秒再访问下个项目。异常结果待人工检查。复采时用独立空目录，校方内容有更新时发布新版本，避免覆盖原始资料。

```bash
node university/policies/usc_source.cjs tmp/review-usc ALL
python -m university.policies.usc_pack tmp/review-usc tmp/review-usc-published --edition campus
python -m university.policies.usc_campus --review-cache tmp/review-usc --output tmp/review-usc-published/review.json
```
