# UC San Diego 本科学院与入学类别

[校方历史统计，PDF 第 24、26、28 页](https://ir.ucsd.edu/_files/publications/change-2016-2017.pdf) 按相同六个本科书院分别给出本科在册总量、首次入学的新生、新转学生。抓取 2006 及 2011–2016 各列，逐一核对 21 个校级分项总计。没有用 2006 和 2011 的差值补中间年份。UCSD 的本科书院、主修院系和授课单位是不同维度。

| 2016 书院 | 在册 | 首次新生 | 新转学生 | 扣除前两类新生后的余额 |
|---|---:|---:|---:|---:|
| Revelle | 4,766 | 988 | 450 | 3,328 |
| John Muir | 4,683 | 941 | 447 | 3,295 |
| Thurgood Marshall | 4,451 | 891 | 576 | 2,984 |
| Earl Warren | 4,665 | 964 | 420 | 3,281 |
| Eleanor Roosevelt | 4,702 | 976 | 516 | 3,210 |
| Sixth | 4,860 | 986 | 475 | 3,399 |
| 合计 | 28,127 | 5,746 | 2,884 | 19,497 |

`history` 保存逐年原表及合计。以上余额由三表直接相减，未细分往届转学生或学生学籍等级。不能把余额均分到二至四年级，也不能将所有新转学生指定为三年级。

## 独立校验与口径差

[2016–17 学生画像第 1、2 页](https://ir.ucsd.edu/_files/stats-data/profile/profile-2016-2017.pdf) 的校级人数、六书院、两类新生与历史统计 2016 列分别相等。画像另报 2016 秋新入学合计 8,630，等于 5,746 加 2,884。

画像第 2 页中列还给出两个**相互独立的边际表**。按照各图横坐标分别排列旋转的类别标签与数值，再按列关联。保留每格人数与原始一位小数百分比，并按 28,127 逐格复算舍入。学科图 7 类、主修院系图 12 类各合计 28,127。主修院系图包括排名前十项、其他及未声明。未声明为 1,429，另图 Special/Undeclared 为 4,667。不得将两个标签合并，也不能从两张边际表还原学生所属书院与主修的联合表。

[数学系评审第 3 页](https://undergrad.ucsd.edu/_files/dept-reviews/Math_2016-17_ug%20review.pdf) 称 2016 年本科数学主修有 2,395，画像图中 Mathematics 为 2,336。调用 [ucsd_reviews](ucsd_reviews.md) 读取评审数，保留画像减评审的差 −59。未确定时点、重复主修和统计学归属是否相同，两数分别保留。

## 复用

- `rows(year=2016)` 每个年份返回 18 条 `(college, entry_type, count)`。类别依次为 `first_time_freshmen`、`new_transfers`、`remainder`。仅最后一项为推算余额。
- `compare(histogram, year=2016)` 接受同形汇总，`None` 可表示缺失类别或书院。返回原始两侧分母、缺项人数和归一化频率差的绝对值和的一半，以分数字符串存储。缺项不从分母扣除。该值不能用于判断选课满足率。
- `margins()` 单独返回 2016–17 画像的 `fields` 和 `departments` 两个字典。不得在两者之间构造学生身份或推断共同选课。实际学籍、跨院选课人次与逐课教学量均未知。
- `progress_rows()` 生成 7 行历史参考。文件、图表页码及选中事实摘要见同名 JSON。原 PDF 不随项目分发，在线重读依赖 PyMuPDF，离线只用标准库。

```powershell
python -B -m university.census.faculty_detail.extension.ucsd_college check
python -B -m university.census.faculty_detail.extension.ucsd_college replay
python -B -m pytest university/census/faculty_detail/extension/test_ucsd_college.py -q -p no:cacheprovider
```
