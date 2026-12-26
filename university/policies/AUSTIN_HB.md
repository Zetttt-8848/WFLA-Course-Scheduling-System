# UT Austin · 2026 秋课程文件登记 P87

[校方 HB 2504 说明](https://provost.utexas.edu/finance-reporting-compliance/hb2504/)及[公开查询表单](https://utdirect.utexas.edu/apps/student/coursedocs/nlogon/)提供课程文件入口。2026-12-26 UTC 逐科选择 2026 Fall、In Residence。按 [P86](AUSTIN_NEURO.md) 8 个首秋课号，另核 3 个疑似冲突课号。11 次查询的独立表格合计 700 行。规范化代码内的空格后按原后缀精确筛选，排除 1 条不同后缀 CH 301C。保留前导零、班号及课程大纲一列的公开链接。未读取履历和调查内容，原页面与逐项链接投影不随仓库发布。

| 课号 | 两表同号 | 只在打印版 | 只在课程文件索引 |
|---|---:|---:|---:|
| C S 312 | 10 | 2 | 0 |
| M 408C | 31 | 2 | 0 |
| M 408N | 6 | 0 | 0 |
| CH 301 | 25 | 0 | 0 |
| CH 104M | 140 | 10 | 0 |
| BIO 311C | 90 | 0 | 2 |
| UGS 302 | 64 | 12 | 3 |
| UGS 303 | 281 | 30 | 19 |
| 合计 | 647 | 56 | 24 |

打印版有 703 个号，课程文件索引有 671 个号，并集 727 个号。课程文件指向 295 个不同的 UTdirect 文档及 38 个 Simple Syllabus 入口。多个班号可共用文件，访问链接数不等于核清的时段数。另 3 科有 28 个匹配号，打印版 GRG 401C 39290 的文件未命中。[清单](austin_hb_manifest.json)保存逐课查询参数、汇总和非公开投影的校验值。

- `print_only` 表示在给定检索条件下无同码同号文件。未命中可能源于缺交、转号、撤班或其他变化，不能直接判定停开。
- `document_only` 表示在课堂文件表出现且打印版没有对应课号和班号。例如 BIO 311C 的 51593、51594。未复核具体时段前不能直接把这些号作为可用班次。
- `both` 仅建立文档行与班号的对应。标题、日时、房间、教学安排、资格和可用名额仍须单列。本批不下载全部课程文件，不将文件入口等同于已核验的大纲内容。

## 安全复核

```sh
python -m university.policies.austin_hb
python -m university.policies.austin_hb --fetch-index local-hb.jsonl
python -m pytest -q university/policies/test_austin_hb.py
```

第一条只读冻结统计。第二条按公开表单手动触发在线查询，每次间隔至少 4.2 秒，仅保存 `term, course, unique, kind, url, line`。`line` 从结果表体首行起按 1 计。在线内容有变动会停止与冻结版的联结，另留新版本供对照。印刷投影通过 [P82](AUSTIN_PRINT.md) 生成。请在非公开目录保存本地结果。设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 启用全量离线对照测试。

```python
from university.policies import austin, austin_hb as hb

printed = austin.sections("local-austin.jsonl")
docs = hb.sections("local-hb.jsonl")
assert hb.statistics(printed, docs) == hb.summary()
by_number = list(hb.compare(printed, docs))
```
