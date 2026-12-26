# UT Austin · C S 312 晚考和教室 P89

2026-12-26 UTC 核对 [登记索引 P87](AUSTIN_HB.md) 的班号与 [大纲 17399112](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17399112/) 及 [17399113](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17399113/)。两份文件的 SHA-256 相同，直接关联 7 个班号。另一入口 17399111 在本批核验时超时，对应的 54905、54910、54915 只使用前两份相同文件所列的完整配套表。54900 和 54935 只出现在 [P82](AUSTIN_PRINT.md)，未据此推断取消。

- **周一小班**。大纲 p.4 要求参加自己登记的小班，明确列出 10 个班号，星期、时刻、房间均与打印版相符，不能把不同号的讲授和小班拼接。
- **大课地点**。p.1 的 MWF 三个时刻表未直接列班号。用原打印版的讲授日时匹配后，其中 10:00–11:00 对应 UTC 4.134。54920、54945、54950、54955 原打印为 JGB 2.324。`overlay` 只在另行标明的情景更改这 4 个位置，保留其他字段。原版可以独立运行。
- **考核**。p.3 三场课外考试依次是 9 月 30 日周三 18:30–20:30、11 月 4 日周三 18:30–20:30、12 月 10 日周四 09:00–11:00。10 月 7 日、11 月 11 日和 12 月 14 日各有一次同钟点可选重考。不能因允许重考而删除初次考试占用。考场及容量未确认。
- **实际影响**。与 [P86](AUSTIN_NEURO.md) 703 个候选号按日期和本地钟点比较，UGS 303 的 67885 第 2 个组件在前两次晚考日重叠。此比较包含常规授课日，不能据此排除其他正式期末冲突。

补充核实 [P88](AUSTIN_REVISIONS.md) 中 BIO 311C 的对应关系。[17364716](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364716/)、[17364719](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364719/)、[17364720](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364720/) 三份文件 SHA-256 相同，覆盖合计 18 个号。前两份补足此前 12 个号的直接来源，包括 51410 讨论室 MEZ 2.124。可在 P88 中另行测试 `allow_related=True`。

```python
from university.policies import austin, austin_hb as hb, austin_cs312 as study

rows = austin.sections("local-austin.jsonl")
docs = hb.sections("local-hb.jsonl")
print(list(study.evidence(rows, docs)))
candidate = list(study.overlay(rows, docs))
print(list(study.exams(include_retakes=True)))
```

```sh
python -m university.policies.austin_cs312
python -m pytest -q university/policies/test_austin_cs312.py
```

沿用 P87 的 `WFLA_AUSTIN_PRINT`、`WFLA_AUSTIN_HB` 环境变量做全量匹配。`verify_directory(directory)` 可核对按文档编号命名的 5 个本地 PDF 原件。仓库不分发原文件。
