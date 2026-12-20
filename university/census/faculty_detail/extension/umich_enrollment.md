# Ann Arbor 按学籍等级、学术单位及专业字段的注册统计

[University of Michigan 注册处](https://ro.umich.edu/reports/current-reports) 公布的三个 Tableau 视图按秋季统计。使用 [Enrollment by Academic Level](https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/ACADEMICLEVEL) 的原始列名 calc ACADEMIC LEVEL GROUP DESCRIPTION 作为 [Enrollment by Major](https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/STUDYFIELD) 的公开筛选字段，保留 FRESHMAN、SOPHOMORE、JUNIOR、SENIOR 四种原始值。再读取 [Enrollment Summary](https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/UMENROLLMENT)。本批只选常规四个学籍等级交叉，共六份 CSV，查询链接及摘要见 [JSON](umich_enrollment.json) 的 sources。

| 秋季 | Freshman | Sophomore | Junior | Senior | 四级和 | 其他等级 | 校方全部等级 | 有值交叉格 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 | 5,558 | 8,081 | 8,875 | 11,663 | 34,177 | 18,678 | 52,855 | 385 |
| 2025 | 5,891 | 7,919 | 9,206 | 12,062 | 35,078 | 18,410 | 53,488 | 388 |
| 2026 | 5,839 | 8,789 | 9,200 | 12,778 | 36,606 | 17,575 | 54,181 | 385 |

## 统计单位和校验

- facts 按 FA 年份组织。四个大写学籍等级之下，外层为 STUDENT ACADEMIC GROUP DESCRIPTION group，内层为 calc STUDY FIELD DESCRIPTION。原表人数为 COUNT DISTINCT STUDENT。每个等级的 All / All 是独立总行。
- levels 提供各学籍等级 × 学术单位的对照，summary 是全校各单位的独立汇总。保留 NCFD、MASTER、DOCTORATE 和 GRAD-PROFESSIONAL 以核对，但它们不进入表内四级和。仅凭这些数据不能将四级和认作 IPEDS 全体本科或排课需求分母。
- checks 保存分组规模与核对结果。每次按等级过滤后，先检查过滤页和等级表的去重总量，再把非合计的专业项逐单位相加，核对整行分组分布。八个等级的各单位合计以及全校总数均与汇总表一致。任何筛选忽略、缺失分组或总数变化都会停止重放。
- 三个秋季共 1,158 个公开交叉格。每期有 15 个报告单位。空缺的字段组合保留为缺项，没有补零。保留原有联合领域、未申报、未分类等名称，不以标签相似合并学院或专业。2026 年秋季 Senior 的 COMPUTER SCIENCE 在 Engineering 为 567，在 Literature, Sci, and the Arts 为 407。ENGINEERING: FIRST YEAR 这一领域名称在 Senior 下也有 18 人，所以不能用专业字段推定等级。
- 校方未在该导出中提供每个人的多专业规则、课程请求、教师指派或历年转移。相加一致只验证所选分组的统计关系。无个人记录，不能把不同学期当作去重人数。

## 运行

~~~sh
python -B -m university.census.faculty_detail.extension.umich_enrollment check
python -B -m university.census.faculty_detail.extension.umich_enrollment replay
python -B -m pytest university/census/faculty_detail/extension/test_umich_enrollment.py -q
~~~

重放只使用标准库，最多并发两份 CSV。progress_rows() 每期返回一条真实局部证据。
