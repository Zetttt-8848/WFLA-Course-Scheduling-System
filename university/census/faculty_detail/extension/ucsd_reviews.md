# UC San Diego 历史评审中的本科教学分工

四份校方评审可区分院系服务教学、专业人数及教师课程量。报告年份不保证是学籍统计学期。表格列出报告的限定词，JSON 用 `approx`、`expected`、`standard`、`typical` 分别标明约数、预期、标准和典型区间。不得用作今天单名教师的可用学时或全校排课容量。

| 来源及页码 | 可复核值 | 已知边界 |
|---|---|---|
| [Mathematics 2016–17，PDF 第 3 页](https://undergrad.ucsd.edu/_files/dept-reviews/Math_2016-17_ug%20review.pdf) | `majors_and_faculty` 按本科数学主修、教师数依次记 2012 年 [572,53]、2016 年 [2395,55]。主修增长超过 318%，教师增加 2，2016 人师比约 44。每年标准 4 门，不抵扣博士指导。 | 数学系含统计。服务全校的修读规模约 20,000，另报每名教师约对应 360。原文未说明重复选课去重，不能减去 2,395 获外系学生人数。低阶课大量依靠讲师和访问教师。 |
| [Bioengineering 2016–17，PDF 第 3 页](https://undergrad.ucsd.edu/_files/dept-reviews/Bioengineering_2016-17_ug-program-review.pdf) | `track_majors` 四方向 186、220、133、90 项，共 629。教师平均授课中本科和研究生各 50%。自评每年均值约 3–4 门，评议按标准讲授课约 3 门。 | 新生研讨课、设计项目与标准讲授的处理不同。新进教师有减免。133 项 Bioinformatics 所属方向与 CSE 和 Biological Sciences 共享，只登记一次，跨单位分配未知。 |
| [Biology 2014–15，PDF 第 3、10 页](https://undergrad.ucsd.edu/_files/dept-reviews/BIOL_2014-15_ugreview.pdf) | 约 5,500 个主修。第 3 页按 ladder-rank 约 1.5 门、teaching faculty 每年 6 门记录。第 10 页按研究教师和 LSOE 分别复核为 1.5 和 6。 | 半门可以是合授的研究生研讨课或本科高阶课。教学岗承担较多实验课，课程数无法直接换算为钟点。本科份额未知。 |
| [Linguistics 2017–18，PDF 第 2 页](https://undergrad.ucsd.edu/_files/dept-reviews/Linguistics_2017-18_ugreview.pdf) | 2016–17 学年本科语言学选课 2,883 人次，语言教学 LLP 另 2,215，传承语言 HLP 另 359，原表分项相加 5,457。评审时约 150 主修，约 13 名教师，常规教师预期每年 4 门，典型本科占 2–3 门。 | 只首项明确限定本科课程。LLP、HLP 是课程注册量，三项相加保留人次。非本专业占多数的文字说明、Revelle 和 Eleanor Roosevelt 学院使用 LLP 的说明都没有具体分配数。服务事务会降低实课量。 |

`references()` 以院系为键返回原单位的数值与未知值。`progress_rows()` 分年份与评审期给出 6 条参考行，不将学生主修记录拆为独立需求、不把人数与选课人次相加。来源 URL、日期、文件摘要和选中事实摘要保留在同名 JSON。只归档聚合值，不包含人员。

[第三周登记页](https://blink.ucsd.edu/instructors/courses/enrollment/week3.html) 链接的仪表板在本次核查返回错误。[历史档](https://blink.ucsd.edu/instructors/courses/enrollment/week3Archive1.html) 的 2016 秋第 3、5、7 表链接落到相同的 TritonLink HTML，未取得 PDF。不能据此把跨院教学量分摊到主修或学籍等级。若将来校方恢复归档，先核对学院表与专业表的主修合计，再将明确含双、三主修的第 4、6 表单列。

```powershell
python -B -m university.census.faculty_detail.extension.ucsd_reviews check
python -B -m university.census.faculty_detail.extension.ucsd_reviews replay
python -B -m pytest university/census/faculty_detail/extension/test_ucsd_reviews.py -q -p no:cacheprovider
```

离线校验只用标准库，在线重读四份 PDF 使用 PyMuPDF，不改快照。
