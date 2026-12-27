# P96 · UT Austin 2026 秋大纲文件覆盖审计

依[校方说明](https://provost.utexas.edu/finance-reporting-compliance/hb2504/)与[公开表单](https://utdirect.utexas.edu/apps/student/coursedocs/nlogon/)，只核 [P87](AUSTIN_HB.md) 中八门课的大纲列。不读取教师履历、评价、学生系统或需认证的内容。以下为 2026-12-26 UTC 的文件获取情况。**获得文件不等于复核了班表或取得报名权。** 具体时刻以各证据批次正文和来源页码为准。

| 课号 | 索引号 | 关联完整 PDF 的号 | 成功 URL | 不同 PDF |
|---|---:|---:|---:|---:|
| C S 312 | 10 | 7 | 2 | 1 |
| CH 301 | 25 | 15 | 8 | 5 |
| CH 104M | 140 | 135 | 135 | 1 |
| M 408C | 31 | 27 | 13 | 13 |
| M 408N | 6 | 6 | 3 | 3 |
| BIO 311C | 92 | 88 | 15 | 7 |
| UGS 302 | 67 | 51 | 51 | 51 |
| UGS 303 | 300 | 251 | 58 | 58 |
| 总计 | 671 | 580 | 285 | 139 |

295 个校方 PDF 地址逐一检查，按已知 URL 去重，取得文件才可按 SHA-256 再去重。成功文件总页数按链接计 4,684，按不同文件计 1,330。580 个号中另有 8 个对应同一 CH 301 文件，文本编码异常，保留 `text_unclear` 而不填时刻。8 个 URL 涉及 15 号因连接中断或超时未取得完整响应，2 个涉及 2 号因早期本地 12 MB 读取上限未完整读取。另 38 个 Simple Syllabus 入口涉及 74 号，普通访问抽检未取得可核的正文；这里不访问相关后台，也不把未核入口当作无大纲。表中计数只以注册号直接链接为准。例如部分 [CS 312](AUSTIN_CS312.md) 号还出现在其他文件的时间表中，但不能据此给原链接补计成功。资料不附大纲、个人资料或完整链接清单。

## 本地复核

```powershell
python -m university.policies.austin_documents
python -m university.policies.austin_documents --index ut87-hb.jsonl --receipts receipts.jsonl
python -m university.policies.austin_documents --index ut87-hb.jsonl --directory authorized_pdfs --receipts local-check.jsonl
```

第一条只显示冻结汇总。第二条从本地 UTF-8 JSONL 读取 `url` 和 `sha` 字段，第三条从合法持有的文档号命名的 PDF 生成新摘要表。`audit` 将原 285 个成功 URL 按字典序排列，每行依次为地址、一个空格、完整 PDF 内容的 SHA-256 小写十六进制值、LF。计算全表 SHA-256 与 `BATCH_HASH` 比对。原批次缺一份或变一份均无法匹配，新增成功另计。只复核摘要不能重建原文件。大纲可变，公开重取未必复现原版。

如学校当前允许且确需重新获取，可用下列显式选项从经哈希验证的 P87 本地索引，依次处理各公开大纲地址。该命令有最多 295 个不同文档请求，需考虑带宽和等待。不会覆盖已有输出。每次只保留摘要，不写文件内容，使用普通公开访问，相邻请求至少间隔 4.2 秒并尊重更慢的 robots 约束。遇拒绝、重定向、超时、意外内容、36 MB 大小上限等立即停止，已完成的部分仍可核对。默认和测试均不联网。线上重取采用保守的逐项停止策略，未在测试中再次执行全量下载。

```powershell
python -m university.policies.austin_documents --index ut87-hb.jsonl --public --receipts new-receipts.jsonl
```

`status(docs)` 从 `austin_hb.sections` 的记录按原版返回逐号文件状态。设置 `WFLA_AUSTIN_HB` 和 `WFLA_AUSTIN_DIGESTS` 后执行 `python -m pytest -q university/policies/test_austin_documents.py` 可核原版聚合、去重、部分匹配及错误拒绝。
