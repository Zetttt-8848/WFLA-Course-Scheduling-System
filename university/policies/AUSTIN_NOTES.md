# UT Austin 2026 秋 · P83 时段补充与同课核对

本批只读取 [P82](AUSTIN_PRINT.md) 已核验版本的[注册处打印版](https://registrar.utexas.edu/schedules/269/print)。班号、来源页、课程原始排程字段和 P82 哈希均不改变。每个主题标题下的注释适用于其后对应的注册号，以打印页及 `header_page` 复核。仓库只保留提取程序和[汇总清单](austin_notes_manifest.json)，不含大纲原文或个人信息。

## 检查结果

- 3,250 个号至少提取到一项结构化信息。816 个号提及 `same as`，1,922 个号提及 `meets with`。另有 139 个号含 concurrent 字样。前两种关系共有 6,897 个有向课号目标，按原文独立保留类别及明确给出的 topic 序号。其中 5 个 co-meeting 标记受上一版行末连字符处理影响而漏掉，本次从原始行分开解析，包含 08810 和 60755。
- 2,153 个号找到互列课号、同楼同房、星期及时钟一致且推算日期有交集的另一课号。4,104 个候选组件对中 3,131 对还共用纸面教师标签。每对只列一次。一个号可以出现多次，此数不能解释为独立实体班数。未将异号、专题、师资、可选资格或席位合并。多个候选、同姓标签或不同专题仍须教务核实。
- 460 个号有明确学段或日期线索，其中本科编号 55 个。分为 439 个起止范围、16 个明确日期表、4 个分阶段号、1 个仅提供日期提示的号。在 178 条印刷组件上，候选日期集合与 P82 常规推算不同。另附 8 条其他时间记录，房间均未给出。多数涉及非本科层次，仅用于占用风险检查。68 个号的其他特殊标记仍单列，包括期中考试、申请截止日等，不据此变更上课日。

`candidate_dates` 为按普通校历与印刷起止范围求交、注明枚举日或未改变的原推算。若 `candidate_basis` 为 `term_intersection`，只覆盖 P82 常规校历内，须结合 `date_note` 查看校历外的起止点。`explicit_list` 保留明示日期，可能在常规学期外。`special_review` 和 `missing_weekday` 仍需核实。缺日期、缺地点或缺钟点都不能当空闲。`extra_meetings` 必须与印刷行合看，未将其他阶段的教室或教师复制过来。`19105` 的单独钟点来自备注，置于 `note_start` 与 `note_end`，P82 印刷钟点仍空。`44180` 仅列 10 个周一，应区别于常规日历的 14 个。

## 本地操作

沿用 P82 合法下载的文件和同一解析环境。若无法获取授权版本，只能运行汇总及小样例测试。结果投影留在非公开工作区，命令不会覆盖已有文件。

```sh
python -m university.policies.austin_notes --pdf fall2026.pdf --output local-notes.jsonl
python -m university.policies.austin_notes
python -m pytest -q university/policies/test_austin_notes.py
```

可将 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_NOTES` 指向对应的本地投影，激活全量交叉核验。

```python
from university.policies import austin_notes as notes

rows = notes.sections("local-austin.jsonl", "local-notes.jsonl")
assert notes.statistics(rows) == notes.summary()
candidate_pairs = list(notes.pairs(rows))
```

`pairs` 使用双向课号交叉标记，允许 `same_as` 和 `meets_with` 混合；不把同课号的平行班视为异号关系。没有对主题序号自动配对，不根据教师一致、地点一致或互列课号直接授予联选权。缺少学生需求及实际班额，保留 `real_partial`。
