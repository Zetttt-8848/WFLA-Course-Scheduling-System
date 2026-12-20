# UNC-Chapel Hill 本科实践与研究指导

本批另读 [2024–25 报告](https://bot.unc.edu/wp-content/uploads/sites/160/2025/09/September-24-2025-University-Affairs-Committee-Meeting-Book-PUBLIC_rev-092325.pdf) Table 5 与 Section 6（合订 PDF 第 25–28、30–31、36–47、52–54、57–58 页），以及[2025–26 报告](https://bot.unc.edu/wp-content/uploads/sites/160/2026/09/September-23-2026-University-Affairs-Committee-Meeting-Book-PUBLIC-09.21.2026.pdf)相同两节（第 47–50、52–53、58–68、73–76 页）。与[年度教学量](unc_activity.md)逐文件核对同一来源摘要。

## 指导人数的范围

Section 6 的 Teaching Metrics 同列教师分母和本科研究、创作、实践或论文的指导教师数。普通本科讲授课没有按此表统计全体教师。表中每单位还列硕士项目指导或论文主席、博士委员会主席、受训的研究生教学和研究助理等数据。各类别可交叉。不能把研究生受训数加入教职人员，也不能推算被指导本科生人数。

举例，计算机科学系在 2024–25 的 29 名表列教师中有 27 名列入上述本科指导类别，印刷占比 93%。2025–26 为 23 / 34，印刷占比 68%。这是院系类别人头，没有教师身份，不能推为同一批人或当期可排课时。

| 学年 | 计划分项明细行数 | 教学表行数 | Section 6 正文分母 | 教学表顶层所列教师和 | 两者之差 | 本科指导列缺失的末级行 |
|---|---:|---:|---:|---:|---:|---:|
| 2024–25 | 97 | 102 | 2,997 | 3,059 | +62 | 0 |
| 2025–26 | 97 | 88 | 2,955 | 3,157 | +202 | 14 |

两年中表列的顶层单位范围不同。2024–25 医学院 Section 6 末行教师 1,311，含 Centers, Institutes & Administration 的 62 人，Table 5 医学院为 1,249。2025–26 教学表的顶层人数和虽与 Table 5 校级 3,157 相同，Section 6 正文却写 2,955。**不能由这些行推断去重本科授课教师或本科指导教师的校级总数。** `ug_supervision_sum_visible_top_rows` 仅为有值顶层行的机械加和，2024–25 为 674，2025–26 为 688。后一期 Social Work 这一列空白。未向缺行分配任何差额。

## 分母与列对照

- `table5` 每行依次为交工作计划的教师数、教学、研究创作、服务、临床和公布的总百分比。按标签路径分组，比例不做重新归一。2025–26 Table 5 顶层分项合计 3,153，比 3,157 少 4。Government 在 Table 3 是 40，在 Table 5 是 36。Table 3 校级教学投入占比 29%，Table 5 为 28%。2024–25 的 Data Science 与 Dentistry 也有比例差。逐项保留两表，未选择填充另一表。
- `teaching` 的九个数字列依次为教师数、本科指导数及百分比、硕士项目主席数及百分比、博士委员会主席数及百分比、研究生教学助理及同类成员受训数、研究助理及同类成员受训数。不同年度的完整用语与教学范围以所引原表为准。
- 根据表头选取教学区域，按水平坐标定位九列。2025–26 Social Work 的 14 和 33% 落在博士委员会两列。本科两格为空。该年医学院 Clinical 的 13 行本科指导栏为空，公布的汇总 16 与另 7 行已列人数和之差为 6，保持未知。遇零分母时保留原表印刷值，不计算比例。每表保存实际 PDF 页码、名称、路径和合计标记，子项核算允许部分缺失，已列之和与公布值的差额另记。
- `aggregate=true` 用于分部和学院合计，禁止与明细同列相加。表间名称截断和行政归属可能不同，未从相似名称推导一一映射或跨单位去重。

## 复读

```bash
python -B -m university.census.faculty_detail.extension.unc_supervision check
python -B -m university.census.faculty_detail.extension.unc_supervision replay
python -B -m unittest university.census.faculty_detail.extension.test_unc_supervision
```

离线核对用标准库，联网读 PDF 另需 PyMuPDF。进度 `unc_supervision.progress_rows()` 仅提供两行校级范围标识、缺口和分母差异。
