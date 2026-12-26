# UT Austin · 印刷自冲突的课程大纲对照 P88

2026-12-26 UTC 对 [P82 印刷版](AUSTIN_PRINT.md) 与 [P87 公开文件索引](AUSTIN_HB.md) 的 5 个疑点做独立核对。原 PDF 的页内坐标与词序均支持 P82 的双时段，未发现能直接解释重叠的分周条款。学校公开的课堂文件另有以下线索。所有变化限对照试验，不能据此宣称校方改了登记、房间或出勤义务。

| 班号 | 印刷证据 | 后续证据和处理 |
|---|---|---|
| 15375 · E S 277K | p.89 周五有两个时段重叠 | [课程文件 p.1](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17387662/)页首为 Fall 2026，另有旧日期。只列周一、三 08:00–10:00 ECJ 3.122，组件数变化。默认保留打印版，单独测试替换 |
| 39285 · GRG 401C | p.210 周一 09:00 同时要到两楼 | [课程文件 p.1](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17365536/)核实周一三五 09:00–10:00 ART 1.110，另须每周一次 75 分钟实验，RLP 3.102。未提供这个号的实验时段，不消除冲突 |
| 39290 · GRG 401C | p.210 周三 09:00 同时要到两楼 | 本次文件登记未命中。不将 39285 的实验安排复制到这里 |
| 51725 · BIO 311C | p.268 周三 12:00 同时在 GEA 105、PAR 101 | [课程文件 p.3](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364720/)附完整对应行。保留 MWF 12:00–13:00 GEA 105，讨论改为 W 16:00–17:00 ECJ 1.222 |
| 62810 · SDS 320E | p.316 周三 15:00 开始实验，与讲授重叠 | [课程文件 p.1](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17373301/)给出 MW 14:00–15:15 UTC 4.112、T 13:00–13:50 FAC 101B |

BIO 文件 pp.2–3 共列 18 个号，6 个号由索引直接指向本文件，其他 12 个有各自文件。附列号只在 `allow_related=True` 时参与对照。其中 51410 补出讨论室 MEZ 2.124。此文件 p.9 另有 9 月 14 日、10 月 9 日、11 月 9 日三场 50 分钟随堂测验，避免重复占用，12 月 10 日期末仅作日期提示。SDS 时钟为授课截止，`room_end` 另保留带间隔的保守资源情景。没有把文件未写明的师资另认成已验证。

默认 `overlay` 仅对大纲直接对应且组件数未变的 8 个号使用文件钟点，其中 51725、51730、51735、62810、62815 合计 5 个变化。上述 5 个疑点剩 3 个。单独指定 `allow_component_replacement=True` 可用 15375 的替代安排，仍缺取消原额外时段的明文。

```python
from university.policies import austin_hb, austin_notes, austin_revisions as review

rows = austin_notes.sections("local-austin.jsonl", "local-notes.jsonl")
docs = austin_hb.sections("local-hb.jsonl")
comparison = list(review.checks(rows, docs))
sensitivity = review.overlay(rows)
```

```sh
python -m university.policies.austin_revisions
python -m pytest -q university/policies/test_austin_revisions.py
```

设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 运行本地全量核对。`--print-file` 加 `--index` 输出 23 条最小字段对照；用 `--dir` 指向自行获准下载、按数字文档号命名的 4 个 PDF（例如 `17364720.pdf`）可核验哈希与页码。源文档不随仓库保存。
