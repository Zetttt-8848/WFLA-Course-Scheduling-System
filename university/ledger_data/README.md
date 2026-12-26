# 联合排课进度表

此目录按每 2,048 行分段保存一份有序 JSON Lines 表，最后一段可更短。按 [index.json](index.json) 中的次序连接全部分段就是完整表，每行对应一个学校、学期、情景、运行版本及证据类别。不得只取第一段作分母。哈希按 UTF-8 和 LF 换行计算。

- `python -m university.ledger` 在本机快速还原 `university/progress.jsonl`，先核对段名、行号及分段和全表 SHA-256。
- `python -m university.progress --check` 根据全部原始实验和统计入口重新构造台账，逐行与这里的版本比较。
- `python -m university.progress --xlsx output/research/progress.xlsx` 更新同一份台账并按证据类型导出电子表格。本机合并副本、生成的工作簿均不重复提交。

字段见 [评测协议](../campus/PROTOCOL.md) 与 [生成脚本](../progress.py)。只有 `real_full` 能报告真实全校验收。未核验、无受损人群和未知数据在相应字段留空。仿真的 95% 阈值与真实验收独立。
