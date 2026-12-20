# 南加州大学 2026 秋公开注册组件

本版为 2026-12-20 的**局部公开记录**。[注册处项目索引](https://classes.usc.edu/term/20263/catalogue/program)列出 26 个学院代码、244 个学院与项目组合，ANAT 在两个学院分别列出。初版 `engineering` 采集 ENGV 下全部 16 个项目及 DRNS 的 MATH、ECON、ENGL。正文统计及默认 API 锁定此版，增加其他版本不会改写这组数。含本科和研究生班，未按课号推断层次，也未将项目代码当成学生专业。

| 复核层次 | 19 个项目的首版 |
|---|---:|
| 有记录的课程组 | 727 |
| 列示的组件班 | 1,558 |
| 含明确周时刻的组件班 | 1,350 |
| 完整班对应的时段行 | 1,355 |
| 按学期和五位班号计的不同班号 | 1,436 |
| 其中钟点完整 | 1,236 |
| 跨列重复班号 | 120 |
| 组件、时刻、学分或分母不一致的重复班号 | 0 |
| 另列异号的课程组 | 60 |
| 公开注册分母 | 1,558 行均有 |
| 显示 D-clearance 图标 | 768 行 |
| 班级公开教室 | 0，地点栏全部要求登录 |

## 对接约定

[CSCI 页](https://classes.usc.edu/term/20263/program/CSCI/school/ENGV)示例的课程组使用 `CSCI 103`。保留注册处的原始字母后缀和大小写。其他年度手册的 `CSCI 103L` 等字面不同的代码只能另行核对。[技术与应用计算项目说明](https://tac.usc.edu/faq-original/basics/)确认 ITP 更名 TAC。院系更名没有证明每个旧课号的对应关系。

| 接口 | 数据单位和解释 |
|---|---|
| `inventory()` | 全部官方项目。school、program、sampled 和 source 可过滤。项目中含多个学习层次 |
| `sections()` | 每条页面记录一行，含来源、检索时刻、panel、row、五位 section、course、also_listed、component、units、section_max、intervals 和 clearance_icon |
| `meetings()` | 每个同班时段一行，保留无钟点记录。按 interval_index、intervals_in_section 保持同班原子性。周四 R，周日 U。日期未建立对应时 first 与 last 留空 |
| `identities()` | 每个不同班号一条，含所有列名和来源。容量统计按此键先去重。不一致时不输出统一钟点和上限。不同号之间是否共用名额仍未知 |
| `courses()` | 组件类型、公布顺序、各类型分母汇总和名义上界。单位为单个课程组，同班跨列时不能相加 |
| `program_totals()` | 同一项目页内不同班号的注册分子和分母合计。仅发布班号数、分子和分母都至少 10 的 18 页。无逐班注册人数。课程内组件重复计入注册人次，异号可能跨项目重复，禁止跨页相加为学生数或席位 |
| `rooms()`、`sessions()` | 校级独立资料，不默认与班级联结 |

[本科课程类型指南](https://academicprograms.usc.edu/wp-content/uploads/2025/08/AEA-Navigation-Guides-Course-Types.pdf)要求多类型课程每类选一个，[校方问答](https://ask.usc.edu/s/article/000002229)说明实验、讨论、测验与特定讲课可能绑定。保留项目页的展示顺序供核查。多讲课页有些是逐组排列，有些先列出多班讲课再列支持组件，无法仅靠先后关系确定注册系统的配对。84 个单讲课的多类型组只能列为候选。71 个多讲课的多类型组保留全部组件和待核关系。组合类型如 Lecture/Lab 不拆成两次需求。TBA 组件应阻止一份课表被判定为时间已全部核验。

在只考虑各类公布分母的情况下，每组完整席位数最多为各类之和中的最小值，计算还要求班号无重复和无冲突。例如 CSCI 103 的讲课、实验、测验分别公布 220、221、220，名义上界 220。CSCI 104 三类分别为 210、192、210，名义上界 192。上界基于表中分母，不等于真实报名上限、尚余名额或已获批准的人数。页面的 D 标记按观察日记录，不能倒推注册首日状态。[注册限制说明](https://ask.usc.edu/s/article/000001865)指出 R 类也可能有先修条件、专业或年级限制。CSCI 的校外班另要求 DEN 资格。未核验学生身份、师资、申请顺序、跨校区距离或真实教室占用。

## 学段和教室

[注册处学段说明](https://arr.usc.edu/schedule-of-classes/)与[9 月 16 日版 Fall 2026 学段表](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf)有 99 个代码和 46 种不同授课日期范围。[结构化记录](usc-sessions.json)将首末授课日、注册截止、撤课期限、学段休息日和期末考试另列。学段 001 与 046 均为 8/24 至 12/4，278 为 8/24 至 12/9。注册处提示静态表可能未反映后续变更。尚无逐班学段引用，不能对全校套用 001。

[Room Finder](https://sites.usc.edu/roomfinder/) 公开索引可核对 [219 间教室](usc-rooms.json)，UPC 212 间，HSC 7 间。采集自 Exa 返回的学校公开表，逐列提取房间号、校区、设施类别和名义容量。网页未标适用学期。包含过往小样本中的同号教室，不能相加。地点栏要求登录的班次仅记录 sign_in。没有访问受限内容，没有把任一房间假定为当期可分配。

## 复现

```bash
python -m university.policies.usc
python -m university.policies.usc --course "CSCI 103"
python -m university.policies.usc_sessions
python -m pytest university/policies/test_usc.py -q
```

```python
from university.policies import usc

for r in usc.sections():
    if r["course"] == "CSCI 104":
        print(r["section"], r["component"], r["section_max"], r["intervals"])
print(list(usc.progress_rows()))
```

公开数据复采可用 Node 与 Playwright Chromium，学段 PDF 另需 requests 和 PyMuPDF。选择空目录，保持单个浏览器串行访问。若站点返回访问限制，停止采集并人工核对。输出仅包括公开字段，材料不包含页面全文、姓名或私人账户。公开课表可变化，核对时按检索时间和归档版次区分。首次样本的项目选择见下，ALL 才尝试全索引。重新打包写入新目录。文件按项目分片，每片有 SHA-256 摘要。原快照的核对入口见[索引](usc-fall/index.json)和[清单](usc-fall/manifest-engineering.json)。

```bash
node university/policies/usc_source.cjs tmp/policies/usc-new ENGL CSCI MATH EE ECON AME ASTE BME CHE CE DSCI ENGR EIS ENE ISE MASC PTE SAE TAC
python -m university.policies.usc_pack tmp/policies/usc-new tmp/policies/usc-checked --edition engineering
python -m university.policies.usc_sessions --capture tmp/policies/usc-sessions-check.json
```
