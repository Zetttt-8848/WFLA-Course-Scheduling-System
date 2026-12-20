# Georgia Tech 数学系联选与 Atlanta 教室参照

采集版本为 2026-12-20。范围是 [School of Mathematics 秋季开课表](https://math.gatech.edu/undergraduate/class-schedule-fall-2026)、[本科 MATH 目录](https://catalog.gatech.edu/courses-undergrad/math/)、[系里公布的联选规则](https://math.gatech.edu/node/99)和 [Atlanta AV 空间目录](https://avservices.gatech.edu/buildings/GA/Atlanta/)。本模块单独保存这一案例，未替换早期 41 校房间样本。两者有交集，不能相加。

| 2026 秋季开课表或独立核对项 | 数量 |
|---|---:|
| 数学系观察到的课程代码和 CRN | 72 和 438 |
| 有星期及起止时刻的 CRN | 426 |
| 能在 2026–27 本科目录中查到课程代码的 CRN | 400 |
| AV 列出的 Atlanta 建筑、空间、有 Seating 的空间 | 49、443、309 |
| 建筑映射且房号与 AV 逐字一致的 CRN | 407 |
| 其中有 AV Seating 的 CRN | 350 |
| 另有相邻版注册处一致数值可供敏感度分析的 CRN | 57 |
| 能按联选字母识别的 lecture 组 | 68 |
| 备选 lecture + studio 对 | 223 |
| 两个房间都有 AV Seating 的对 | 80 |
| 两个房间都有 AV 或跨版本座位参考的对 | 218 |

本科目录共列 82 个 MATH 代码，包括转学课程等。目录命中只说明对应代码在本科课程目录出现，不能认定每个班对所有本科生开放。表中 999 对应目录补前导零后的 0999，同时保留原写法。没有根据编号高低推断学生年级。逐班日期、合班、预约席位、跨校区通行、教师可用性和招生上限均未补值。

## 联选

规则列出 14 门需要匹配 lecture 与 studio 的课。只接受单个字母的 lecture 和同一字母加数字的 studio。12 个不符合该形式的标签保留 unresolved。等候名单、群体限制和特批都可能影响实际选择。两个学分课程以系里公布的标签方式判断角色，不能仅凭每周次数反推。组合字段 `times_known` 和 `both_av_counts` 独立检查，不以未知时间充当无冲突。

例如 MATH 1551 的 A 班（89438）周一、三 08:25–09:15，在 [Weber SST III 1](https://avservices.gatech.edu/building/098/) 有 116 个标称座位。A01（89439）周五 08:00–08:50，在 [Skiles 156](https://avservices.gatech.edu/building/002/) 有 41 个标称座位。A01、A02、A03 均对应同一个 A 班，模拟时所有组合要共享 89438 的同一份资源。公开信息不包含这两个班次的实发招生限额。

## 空间来源和边界

`atlanta-fall/index.json` 保存建筑简称到 AV 代码的人工对照、逐源地址、UTC 读取时间、源摘要及分片校验值。所有简称先按建筑名核对，再要求房号完全匹配。例如 CULC 与 Clough 对应 166，Manufacture R 2405 对应 135。简称映射是本项目的归一化判断。工程楼的 *202、D.M. Smith 的 19 或 21 等未强行改写为其他号码。TBA 无法定位校区。只有与 Atlanta AV 目录对应时附上 Atlanta 校区。AV 标称座位没有给出秋季实际可用时段。

[2025 年版本](https://registrar.gatech.edu/public/files/Centrally%20Scheduled%20Room%20List%202025_0.pdf)和 [2027 春季版本](https://registrar.gatech.edu/public/files/Spring%2027%20Centrally%20Scheduled%20Room%20List.pdf)的注册处教室表分别有 168、181 条参照记录。仅在同一 AV 空间与两版建筑代码及房号对应、两版容量相等时，另列 `reference_capacity`。历史设备、无障碍风险、临时停用和限制标记附原页链接，适用期与当时的具体区间要回到原表复核。任何参考容量和使用标记都不会自动转为 2026 年秋季可用性、班次上限或无障碍承诺。真实全校获配率尚无法验证。

## 复用

```bash
python -m university.policies.atlanta
python -m pytest university/policies/test_atlanta.py -q
```

```python
from university.policies.atlanta import meetings, alternatives, inventory, references
by_ref = {r["ref"]: r for r in meetings()}
print(by_ref["89438"])
print([p for p in alternatives() if p["lecture"] == "89438"])
```

读取本地快照只依赖 Python 标准库。可选重采另需 beautifulsoup4 与 PyMuPDF。采集器以超过 5 秒的间隔依次访问 AV 公开建筑页，不访问日历、预约、接口或个人安排，不保留教师字段。示例日期应换成实际版本日期，使用新的输出目录。

```bash
python -m pip install beautifulsoup4 pymupdf
python -m university.policies.atlanta_sources tmp/gt-cache
python -m university.policies.atlanta --cache tmp/gt-cache --dest tmp/gt-new --version 2026-12-20
```
