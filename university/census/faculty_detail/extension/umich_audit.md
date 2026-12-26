# Michigan Ann Arbor · 四等级之外的本科注册分母

[校方 2026 年 10 月 8 日 Performance Report Card 第 1 页](https://obp.umich.edu/wp-content/uploads/pubdata/mandatoryreports/Section_241_Report_Card_Fall_2026.pdf#page=1) 给出三年独立本科、研究生、全体人数和来源地交叉。[已有注册处四个等级导入](michigan_import.md)仍保留原来的研究边界。本批另读[注册处 NCFD × 学术单位 × Study Field](https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/STUDYFIELD.csv?calc+ACADEMIC+LEVEL+GROUP+DESCRIPTION=NCFD)，结合[注册处全部等级](https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/ACADEMICLEVEL.csv)留存表校验。

|秋季|全体|研究生|本科|Freshman 至 Senior|本科减四级|NCFD|NCFD 单位×字段行|
|---|---:|---:|---:|---:|---:|---:|---:|
|2024|52,855|18,401|34,454|34,177|277|277|15|
|2025|53,488|18,130|35,358|35,078|280|280|15|
|2026|54,181|17,236|36,945|36,606|339|339|18|

三年本科差额均精确等于 NCFD 汇总。MASTER、DOCTORATE、GRAD-PROFESSIONAL 三类之和分别等于三年研究生人数，全校再与注册处 Enrollment Summary 对齐。独立报告按来源地（In-state、Out of state、International）给出各层交叉，三年逐行、逐列复核。2026 秋本科三项 19,097、15,070、2,778 合计 36,945。不能由来源地划分推定国籍。

[工程学院说明](https://bulletin.engin.umich.edu/admissions-3/noncandidate/)说明其本科 NCFD 为非学位身份，可不分年级。没有据此认定每所学院的 NCFD 都是同一身份。五个标签之和重建本科汇总，是跨表算术对照。没有按个人匹配来证明每条记录对应相同报告口径。原有 NCFD 的 UNKNOWN、UNCLASSIFIED 等照录，既不分摊给四年级，也不把 Study Field 当作已申报专业。

## 按校准目标选择导入

- 只需原来四等级时，继续使用 `michigan_import.rows()`，2026 秋为 385 组、36,606。
- 需要数值上覆盖整份报告的本科汇总时，使用 `umich_audit.rows()`，403 组、36,945。已含上述四等级，不能再与前一项叠加。`ncfd_rows()` 仅返回新增 18 组。所有行均为 (level, academic_unit, study_field, count)，去除 All 合计。
- `audit(records)` 检查原 385 组、新 18 组、字段变动、重复、漏项和全体签名。`verify(records)` 同样复核，失败抛出 ValueError。`audited_denominators()` 返回三年对照。没有真实共选、到课或逐人分配数据。
- `progress_rows()` 返回三条分母参考。旧有实验不会自动变更分母或重跑。

## 两份适用范围不同的教学量证据

同一[报告第 2 页](https://obp.umich.edu/wp-content/uploads/pubdata/mandatoryreports/Section_241_Report_Card_Fall_2026.pdf#page=2)只说 Ann Arbor 多数学院的长聘及长聘轨教师名义为 4 门，未在该段写明统计周期或学期拆分，未把 4 直接解释为学期课数。校级报告也明确指出讲师取决于所在单位。[LSA Applied Liberal Arts / University Courses 文件](https://lsa.umich.edu/content/dam/lsa-site-assets/Applied%20Liberal%20Arts%20Course%20Workload%20Standards.pdf)列正常 100% 讲师学年 6 门，秋冬各 3 门，不适用于 Term III。文件援引 2021 秋生效的协议，未确认所有当年合同仍相同。协调 10 班及以上是额外职责举例，并无对应的固定核减量。

```
python -B -m university.census.faculty_detail.extension.umich_audit check
python -B -m university.census.faculty_detail.extension.umich_audit replay
python -B -m pytest university/census/faculty_detail/extension/test_umich_audit.py -q
```

两份 PDF 经页面渲染和文本交叉核对。按坐标重读第 1 页人数三列，去掉不同年度的员工行。联网模式需 PyMuPDF，重读两份 PDF 及 NCFD CSV，复用既有六份注册处来源的版本化转录。重新读取原六份须单独运行 `umich_enrollment replay`。
