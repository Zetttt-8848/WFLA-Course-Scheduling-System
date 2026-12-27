# P100 · UT Austin 班型、课堂人数与注册资格

2026-12-26 查验。秋季印刷版、课程大纲、班型说明、实时注册和教室库存属于不同记录。这里能复核班型、部分课堂规模和注册规则。703 个候选注册号的**初始班额、当前限额、保留席数、已选和剩余数均留空**。不能把未知值当成零或无限量，也没有把教室座位数用作注册限额。

## 公开证据的分母

- [2026 秋印刷课表](https://registrar.utexas.edu/schedules/269/print) 按 P82 的下级和上级课程口径筛选。7,806 个号中，610 个印刷标题组有班型说明。其中 446 组对应 848 个号，标示可容纳 35 人或以下，164 组对应 1,069 个号，标示可容纳 100 人或以上。其余 5,889 号两者均无。标签随标题组传播，不能逐号累加，也没有指明上限适用哪个教学组件。
- P86 的 703 个号中，6 个 UGS 302 号有小班说明。BIO 311C 90、M 408C 33、M 408N 6、CH 301 25、UGS 303 47 个号有大班说明。496 个号没有这两种说明。
- [本科项目说明](https://undergraduates.utexas.edu/academics/signature-courses/about-signature-courses) 描述 UGS 302 研讨班 18 人，UGS 303 讲课 50–250 人、讨论组 17 人。此处作典型班型，不能据此锁死某个小班人数。

| 2026 秋 UGS 303 的公开证据 | 印刷与后续索引 | 可做的判断 |
|---|---|---|
| [大纲第 3 页](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17373436/) | 第 357 页组 7304，69070、69075、69080、69085、69090、69095 | 全班预期 100 人，六个周五讨论班各 16 或 17 人。如总数恰为 100，两个 16 人组、四个 17 人组，共 15 种分配，未指明各号对应哪组。 |
| [大纲第 2 页](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17370884/) | 第 356 页组 7301，69000、69005 | 大纲写全班 50 人。用两个号各乘 17 得不到 50，不能默认各 25 人。改时时段见 P98。 |
| [大纲第 6 页](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17375408/) | P87 后续索引 68572、68573、68574，印刷版未见，核查见 P94 | 全班约 50 人，不并入原 703 号。 |

`stated()` 按文档保留三条人数线索和文件摘要。`discussion_scenarios()` 仅构造第一行的条件人数，不能转为实际初始或剩余席位。

## 申请通道与实际席位分开

[2026 秋注册处的阅读说明](https://registrar.utexas.edu/schedules/269/using) 将实时状态放在在线版，[学期入口](https://registrar.utexas.edu/schedules/269) 说明使用 EID。[状态解释](https://registrar.utexas.edu/schedules/status) 区分空位、条件保留、候补、关班及取消。[校内课程分析说明](https://cloud.wikis.utexas.edu/wiki/spaces/~sl39624/pages/48138323) 又分单班和关联班合计、当前注册和限额。这里只读取公开说明，没有进入注册系统或调取内部报表。未发现该学期 703 个号逐一对应的公开席位账。大纲是否可下载也不表示班次开放。

[Signature Course 注册指引](https://undergraduates.utexas.edu/academics/signature-courses/register-signature-course) 未标固定年份。`signature_gate` 对普通秋季申请作独立预检，调用方给出身份类别、时段和手头已有的状态。条件保留须经资格核对，关闭无加人渠道，这类课不设候补。正式注册还须检查所有印刷的项目限制、先修和已有占用。

- 一年级和在 UT 第一年就读的新转学生在自己的注册时窗可申请开放班。暑期秋季余位只给正在参加迎新的新生。67380 另限第一年转学生。若分配给某个专门项目，还应保留 P86 的项目门槛。
- 到修读时已完成两个长学期应走继续生通道。四月普通秋季路径限开放的 UGS 303，经项目办公室处理，需三个开放号码。继续生不能直接选 UGS 302 或保留班。印刷表仍标一年级限制，代码保留人工审核。继续转学生如另走转学生专场须另查，[目前列出的专场](https://undergraduates.utexas.edu/first-year-experience/transfer-year-experience-program/transfer-student-signature-courses) 是 2027 春，未回填。
- `blocked` 仅针对本次普通申请路径。`review` 需核实，`request_only` 也不保证成功。`supplied_status` 是输入情景，`observed_status` 未据此改写。

```python
from university.policies import austin, austin_enrollment as seats, austin_hb

rows = austin.sections(print_path)
assert seats.verify(rows, austin_hb.sections(index_path))
evidence = {x["unique"]: x for x in seats.formats(rows)}
example = next(x for x in rows if x["unique"] == "69070")
gate = seats.signature_gate(example, population="first_year", period="summer",
                            status=None, in_access_period=True, attending_orientation=True)
```

`python -m university.policies.austin_enrollment --verify-pdf PATH` 读取本地经授权取得的 P82 原版 PDF，重算两种班型的标题组清单。省略参数只报告固定覆盖。运行 `python -m pytest -q university/policies/test_austin_enrollment.py`，可设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 启用逐号联结验证。
