# UT Austin 2026 秋公开打印版 · P82

[注册处打印页](https://registrar.utexas.edu/schedules/269/print) 提供 [Fall 2026 courses offered](https://utexas.box.com/v/UT20269CSpdf) 下载。PDF 共 362 页，文件元数据修改于 2026-02-27，2026-12-26 UTC 重新取证。打印页要求最新班次另查 UT EID 登记系统。本批没有登录，无法确认后续换教室、增撤班、限额、实到、保留席位、个人资格或允许的换课。学校在此页提供下载，未找到整份转发授权。仓库只含解析器、汇总核对值和手工测试案例，本地不转存原文、名单、姓名或姓名哈希。

## 可核对范围

| 单位 | 打印版全部 | 本科课号层次 |
|---|---:|---:|
| 独立注册号 | 11,659 | 7,806 |
| 不同课号，含后缀 | 5,210 | 2,845 |
| 学科代码 | 233 | 202 |
| 同号多行 | 2,556 | 2,401 |
| 同号所有行均有日时 | 9,463 | 7,271 |
| 所有行还有房间 | 8,941 | 6,873 |
| 有日时的行数 | 12,047 | 9,698 |
| 有日时及房间的行数 | 11,483 | 9,270 |
| 这些行出现的不同楼栋与房号组合 | 791 | 685 |

三个读取口径分别从两列版面、全文圆点后数字、按页坐标词块识别，同一页和五位注册号多重集一致。496 个号的标题始于更早页。7,377 个主题标题有 5,210 个不同课号，同一课号可以开不同主题。课号层次按[学校编号规则](https://catalog.utexas.edu/general-information/academic-policies-and-procedures/credit-value-and-course-numbers/)区分 3,772 个 lower、4,034 个 upper、3,434 个 graduate；Dell Medical School 的 411 个和结尾两位 00 的另外 8 个保留未知。涉及非本科的行仅供占用排查。课号层次不能判定哪位学生获准修读。所有数据记 `real_partial`，没有全校请求分母。

## 本地复现

从打印页在正常浏览器下载 `fall2026.pdf`。受限、被拒或需登录时停止。可用 Python 3.11+ 和 PyMuPDF 1.28.2 在独立环境运行下列命令。输出使用本地非公开目录，不覆盖已有文件。打印版 SHA-256 和投影 SHA-256 见 [清单](austin_print_manifest.json)。任一版本变化会拒绝套用。

```sh
python -m pip install PyMuPDF==1.28.2
python -m university.policies.austin_print fall2026.pdf local-austin.jsonl
python -m university.policies.austin
python -m pytest -q university/policies/test_austin.py
```

设置环境变量 `WFLA_AUSTIN_PRINT` 指向本地 `local-austin.jsonl` 后，测试再做全量明细复核。无本地明细时可只跑汇总和单元测试。投影只用于获准的本地分析，避免放入版本库。

```python
from university.policies import austin

rows = austin.sections("local-austin.jsonl")
registration = next(s for s in rows if s["unique"] == "58605")
for m in registration["meetings"]:
    print(m["index"], m["days"], m["start"], m["end"], m["building"], m["room"])
```

## 字段与适用边界

- [排课说明](https://registrar.utexas.edu/schedules/269/using)规定一组 `unique` 下所有上课时段都应参加。保留前导零，选择时整组占用。`group` 是按打印顺序标识主题标题的本地键。组件 `index` 自 1 起，不将首行一概判为讲座。25 个注册号首行未定时但有已定时的附加行，不得只排后者。另有 3 行给了钟点未给星期。`unattached_rooms` 保留一行单列的房间线索，不能擅自绑定到上行。
- `page` 和 `column` 从 1 起。星期 `MTWRFSU` 里 R 表示 Thursday，S 对应出现的周末 S，按 Saturday 处理。时钟按当地时间。P 标在印刷结束钟点，开始钟点取结束前同一 12 小时区间内的最近解，12:00 是正午。`end` 为排程边界。[术语表](https://registrar.utexas.edu/schedules/269/terms)的标准 MWF 60 分钟占用含 10 分钟间隔，TR 90 分钟含 15 分钟间隔。不能统一把印刷课段算成净授课时长。例如既有 `profiles.json` 来源 s3 的 58375 授课到 09:50、16:20，打印占用到 10:00、16:30。
- `dates` 是 [2026–27 校历](https://registrar.utexas.edu/calendars/26-27)自 8 月 24 日至 12 月 7 日，扣 9 月 7 日及 11 月 23–28 日后按星期展开的**常规推算**，不覆盖教学大纲中的临时调整。`date_basis` 为 `regular_projection`、`special_review` 或 `missing_weekday`。特殊日期、短学段或考试字样会触发 `special_pattern`，应在确认实际日期前单列。未命中不能保证没有例外，空值不能当空闲。
- `teachers` 仅对打印标签可完整读出者按首次出现分配版本内代号。登记行与首个课段同列，副行无标记时为空数组。`staff_basis` 为 `printed_label_only`、`incomplete_label` 或 `missing`。相同标签可能重名，标签变体可能漏连，匿名键仅用于潜在冲突筛查，不能判定实际教师或助教可用性。
- `units` 按首位数及 [A/B、X/Y/Z 的折算](https://registrar.utexas.edu/schedules/269/terms) 给出编号学分。`standing(completed)` 按已通过及获准转入学分 30、60、90 的分界给出年级。不得用在修学分或选修课号反推。`prerequisite_notice`、`restriction_notice`、`same_as`、`meets_with` 仅标记主题备注关键词。合并行末连字符会漏掉 5 处 `meets with` 字样，精确关系要重看原分行。即使出现同课、联上或相同教室也不能直接合并教师、学分、招生人数或空余容量。
