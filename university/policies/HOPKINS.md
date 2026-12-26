# Johns Hopkins · 2026 秋公开班次、教学日与登记限制

2026-12-26 核查[注册处课程说明](https://studentaffairs.jhu.edu/registrar/students/course-schedule/)及[全校公开课程查询](https://courses.jhu.edu/?terms=Fall+2026)。不登录，不使用需要密钥的[学校接口](https://sis.jhu.edu/api)，只读公开页面筛选结果和展开详情。公开资料未显示批量转载许可，本版共享字段白名单提取器、[独立汇总与页面指纹](hopkins-audit.json)、匿名合成测试和[局部双来源核查](HOPKINS_CS.md)。整套逐班数据仅供有权使用者在本地复建。

## 检索分母

| 界面项目 | 结果 |
|---|---:|
| Fall 2026，未限制层次 | 10,150 条 |
| [Lower Level Undergraduate](https://courses.jhu.edu/?levels=Lower+Level+Undergraduate&terms=Fall+2026) | 1,415 条，48 页 |
| [Upper Level Undergraduate](https://courses.jhu.edu/?levels=Upper+Level+Undergraduate&terms=Fall+2026) | 1,114 条，38 页 |
| 目标两组并集 | 2,529 个不同的课号与班别键，1,312 个课号 |
| 记录有数字限额 | 2,522 条 |
| 组件表 | 3,006 行，484 个登记键有不止一行 |
| 组件周时刻齐全 | 1,903 个键 |
| 可投影候选教学日 | 1,807 个键 |
| 通过日期与名义限额资料筛查 | 1,797 个键，Homewood Campus 1,610 个，Peabody 187 个 |

8 项 Level 计数相加为 10,150。只取名称明确的两个本科层次。1,061 条 Independent Academic Work 及其他层次未强行归入本科。层次不是学生所处年级。按页面首尾序号核完 86 页，页码连续、无空页，汇总时按学期、课号和班别去重，未发现跨页重复。没有统一物理班号，也没有逐一核对所有同课异号、合班与共享席位。名单只代表当时这两项检索的结果。未知的全校需求、独立学生数和注册权限仍然未知。

- 学院按页面登记，Krieger School of Arts and Sciences 1,305、Whiting School of Engineering 631、The Peabody Institute 528、Whiting School of Engineering for Professionals 34、School of Nursing 24、Carey Business School 7。547 个键标有多个学科归属。按标题中带院系前缀的逗号分隔，不拆院系名称内部的普通逗号。汇总中同一条会在多个学科下出现，不能相加。院系并列不能证明课程互认或跨列名额。
- 校园地点逐字保留。Homewood Campus 1,750，Peabody 450，Online 154，另有混合、校外、No Location 等。不能按学院填入校区。时刻和学分用原班号联动。多组件记录只计一个限额，日期和时段按完整组合使用。109 个 Online - Asynchronous 条目仅依据明确授课方式分类，时刻空白本身不能判异步。教学室号和教师未采集。
- 11 个键没有 Schedule。390 个时段明列 TBA。639 个时段无可核组件类型，保留位置和已知日期。PY.425.451 的 01 只写 S，缺本校索引解释，因此保留原值，规范化星期留空。PY.830.301 的 01 标题有四对钟点，展开后仅一条附星期钟点，其余三条 TBA，四条均保留。两例均不计入完整时刻。日期范围共有 23 种。不得将每个范围都扩为全学期。
- [校级 2026–27 日历](https://registrar.jhu.edu/academic-calendar/)给出分院秋假。只为 Homewood Campus、KSAS 和 WSE、且处于 8 月 31 日至 12 月 11 日内的课程，用各时段的原始日期裁剪并扣除 9 月 7 日、10 月 22–23 日和 11 月 23–27 日。[Peabody 校历](https://peabody.jhu.edu/academics/academic-calendar-resources/registrar/academic-calendar/)对秋季全期课程标示 12 月 14 日是授课终点兼补课日，15 日阅读，16–19 日期末。PY Fall 2026 中原表 8 月 31 日至 12 月 19 日、地点为 Peabody 的该学院记录，只按常规周时刻投影至 12 月 13 日，扣同样三段假期。12 月 14 日列入 `makeup_to_check`，不预设补谁的课。跨校区可查[南向班车情景](HOPKINS_SHUTTLE.md)。所有候选日均不证明实际出席。

## 院系复核

[数学系先前核对](TERM_TABLES.md)的 114 个未取消键有 93 个与这次两层结果相交，93 个名义限额全部相同。双方有可读时刻的 70 个键，周时间集合均一致。这 70 个键可按时段匹配 136 处楼名参考，字段 `prior_place` 不提供室号。余下 21 个未匹配键不能据此判定撤班。旧表的 8 个明确撤班仍在本次检索出现，默认从本地迭代结果中剔除。其余检索记录未自动视作开班。2,428 个键没有本次或旧表的正式状态标签，空白不能作为开放证据。

[计算机科学当期院系表](https://www.cs.jhu.edu/fall26/)另有 1 个划线班和 2 个限额冲突班。`review_fields` 为字段冲突列表，标示已报告取消、划线、限额不符、缺数字限额或无整组候选教学日，可重叠。将列表为空的 1,797 个键作为时刻和容量情景输入时，仍未核明个人资格、预留席、教师、室容或共享席位。字段 `flags` 是备注或限制区出现的关键词和栏目提示，例如 942 个班有 Course Restrictions。90 条命中预留相关词语不代表 90 个班实际有预留，不得从中生成资格或配额。

## 干净环境复查

离线阅读使用 Python 标准库。采集前核对学校当日使用条件和站点规则。另装 Node.js、Playwright 和 Chromium，工作目录为仓库根目录。以下 PowerShell 命令将临时依赖和观察文件放在忽略的 tmp 目录内。新复查用独立空目录。请勿把本地检索明细、原网页或访问凭据提交到仓库。

```powershell
npm install --prefix tmp/policies/jhu-tools playwright
$env:NODE_PATH = (Resolve-Path tmp/policies/jhu-tools/node_modules).Path
node tmp/policies/jhu-tools/node_modules/playwright/cli.js install chromium
node university/policies/hopkins_source.cjs tmp/policies/jhu-review lower upper
python -m university.policies.hopkins --folder tmp/policies/jhu-review --compare
$env:WFLA_JHU_OBSERVATIONS = (Resolve-Path tmp/policies/jhu-review).Path
python -m pytest university/policies/test_hopkins.py -q
```

已安装 Chrome 也可用 `CHROME_PATH` 指定可执行文件，跳过下载 Chromium。遇拒绝、异常页、筛选项变化或授课周期标签改变须停止复核。每次翻页至少间隔 6.5 秒，不进行并发请求。检索中断后可在确认继续访问许可和结果分母不变后，复用同一轮的本地页，不改写旧页。首版首次抓取后仅重新核对了早期解析未识别的部分课程标签，核对时逐字段检查原值不变。新建目录使用正式解析器只需一轮。

```python
from university.policies import hopkins, hopkins_cs
folder = "tmp/policies/jhu-review"
rows = list(hopkins.sections(folder))
print(hopkins_cs.compare(rows))
for row in rows:
    if row["review_fields"]:
        continue
    for interval in row["intervals"]:
        assert interval["calendar_dates"]
```

`summary()` 默认只看公开汇总。`summary(folder)` 从本地逐页重算。`sections(folder, include_canceled=True)` 返回全部检索键；默认保留 2,521 个。`meetings(folder)` 展开组件，不能按行累加分母。`--compare` 忽略检索时间，但对照每页字段规范化后的 SHA-256、分页范围和汇总结果。公开班表可能改版、重新排序或撤下。差异应单列，使用 `--folder 目录 --audit 新文件.json` 保存新统计。校方不再显示同批结果时，项目内汇总仍可审计，不能由汇总还原原始明细。
