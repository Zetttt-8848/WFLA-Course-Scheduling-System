# P90b · CH 104M 逐号课程日历复核

2026 年 12 月 26 日，按 [P87 学期课程索引](AUSTIN_HB.md) 的 140 个独立公开入口核对 [P90a 活动日历](AUSTIN_CHEMISTRY.md)。只读取大纲列的公开链接。同一 URL 只接受一次成功响应，各地址在取得文件前无法依 URL 判断是否重复。按字节摘要比对版本，文件内的日历内容只需解读一次。项目不分发校方文档、教师或学生信息。

| 校方发布情况 | 注册号数 |
|---|---:|
| 核到相同的 A 组文件 | 135 |
| 两次传输未取得完整文件 | 5 |
| 只有 2 月印刷记录 | 10 |

传输未完成的号为 52575、52615、52760、52840、53115，只保留其索引存在证据。135 个号共用的 SHA-256 见 `austin_chemistry.DIGEST_A`，其中 66 个印刷首站为 WEL 2.110，69 个为五楼。在 65 对两端都有文件的互补首站中，双方均指向完全相同的 A 组日历。另 5 对各有一端缺文件。仍没有经核准的班号到组别表，也未取得可验证的 B 组日历。因此无法证明“首站决定组别”或“所有实验组都按 A 组活动”。不能将未命中当作取消。

```python
from university.policies import austin, austin_hb, austin_lab_index as idx
rows = austin.sections("ut82-fall.jsonl")
docs = austin_hb.sections("ut87-hb.jsonl")
labels = list(idx.review(rows, docs))
print(idx.validate(rows, docs))
```

`review` 只给各号附加文件复核状态，`calendar_label` 为文件标签。`validate` 默认只复核两表内的链接、首站和数量。第三个参数可提供依法取得的本地 UTF-8 JSONL，每行有 `url` 与 `sha` 两列，后者为完整 PDF 文件 SHA-256 的小写十六进制值。传入时还核对每个成功入口的摘要、版本和缺失范围。若出现新链接或新文档，应另开版次处理。测试可设置 `WFLA_AUSTIN_PRINT`、`WFLA_AUSTIN_HB` 及可选的 `WFLA_AUSTIN_DIGESTS` 后运行 `python -m pytest -q university/policies/test_austin_lab_index.py`。
