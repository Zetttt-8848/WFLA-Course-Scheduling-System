# Tufts 项目、学籍等级和注册分组

[校方 Fact Book Enrollment](https://provost.tufts.edu/institutionalresearch/wp-content/uploads/sites/5/Fact-Book-Enrollment.pdf) 本次读取的版本更新至 2024 秋。第 1–6 页是 2019–2024 六个秋季的历史全、非全日制表。第 7–8 页只给 2024 秋的本科班级分项及说明。校方 “off campus” 在此仅涵盖 Tufts 主办的项目，明确排除学生自行选择的校外留学项目。

| 学士项目 | 一年级 | 往年入学仍列一年级 | 二年级 | 三年级 | 四年级 | 五年级 | 合计 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arts & Sciences (BA/BS) | 1,336 | 8 | 1,285 | 1,208 | 1,251 | 25 | 5,113 |
| SMFA at Tufts (BFA) | 83 | 3 | 58 | 59 | 53 | 未列 | 256 |
| Dual Degree (BFA+BA/BS) | 85 | 1 | 84 | 86 | 62 | 49 | 367 |
| Engineering | 295 | 未列 | 345 | 329 | 334 | 7 | 1,310 |
| 合计 | 1,799 | 12 | 1,772 | 1,682 | 1,700 | 81 | 7,046 |

双学位按校方原行保留一次。第 7 页 Other 另有 110 人，分别为非学位本科课程 55、交换生 10、学士后医学预科证书 23、MyTERN 15、SMFA 学士后证书 7。没有学籍等级的记录均未分摊。全表 7,156 人分列校内全日制 6,686、校内非全日制 162、校内转学 124、校外全日制 146、校外非全日制 38。这里的转学栏独立，不能把它再加到历史表全非之和。校方没有披露选课组合、教室或个人。

## 为什么不能直接套用联邦本科人数

[IPEDS 2024](../../institutions.json) 与历史表全校总人数 13,599、全日制 12,409、非全日制 1,190 均相符。班级表本科范围比 IPEDS 本科 7,126 多 30。第 8 页明确说明医学预科证书 23 人在 IPEDS 属研究生。扣除后仍差 7，这与 SMFA 学士后证书人数相同，但该页未明确后者的联邦归类。保留 7 人未解释净差。不能仅凭数值相等认定分类原因。

## 转学栏能确定到何种程度

以下是**同一项目两张表覆盖相同人群、全非全日制定义一致时的算术推断**。第 3、5 页的 2024 秋全非全日制项目总量，分别减去第 7 页明确标明全非的校内外各列，可得转学栏的两个条件余额。

| 项目 | 原表转学人数 | 条件全日制 | 条件非全日制 |
|---|---:|---:|---:|
| BA/BS | 115 | 107 | 8 |
| BFA | 5 | 5 | 0 |
| 双学位 | 3 | 3 | 0 |
| Engineering | 1 | 1 | 0 |

若转学总计为 T，非全日制余额为 P，某一学籍等级转学人数为 t，则该等级非全日制人数下界为 max(0, P − (T − t))，上界为 min(t, P)。对 BA/BS，继续一年级、二年级、三年级分别有 1、81、33 名转学生。其非全日制范围依次为 0–1、0–8、0–8，同时必须合计为 8。穷举只得到 17 个相容整数三元组。没有挑选任何一个作为实际分配，其他三个项目在该假设下各有一种分配。

## 复核与接入

- `rows()` 返回 56 个有值格，格式为 `(program_or_other_category, standing_or_None, column, n)`。`rows(include_blank=True)` 保留其余 79 个已列行中的空白。未印出的整行不补全。按 PDF 位置读出各原格，逐行、逐列核对原表合计，数字列见同名 JSON 的 `columns`。
- `transfer_bounds()` 返回各项目条件余额与学籍等级区间。`possible_transfer_splits(program)` 按项目穷举 `(standing, full_time, part_time)` 汇总组合，只含印出转学数的等级。单元测试独立遍历 BA/BS 的三个整数范围并比较解集。
- `progress_rows()` 六个秋季分别报告，2024 秋以外的分期没有本次班级明细。联网重放需要 PyMuPDF，引用 URL、日期和原件及选中事实的 SHA-256 见 JSON。离线检查只用标准库。

```powershell
python -B -m university.census.faculty_detail.extension.tufts_program check
python -B -m university.census.faculty_detail.extension.tufts_program replay
python -B -m pytest university/census/faculty_detail/extension/test_tufts_program.py -q -p no:cacheprovider
```
