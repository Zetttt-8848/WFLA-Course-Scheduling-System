# 五个工程本科专业的年级边际

只取学校表中明确列出的年级和学年。45 条专业年度记录各自有来源状态。没有按课号判年级或把第一年填零。表格未给个人资格、转学、跨专业重叠、当期课程请求或本科授课工时，不能累加成全校需求。各专业末期不同，不拼成同一学期。

| 专业表及来源 | 时期和统计口径 | 最新已读的年级格 |
| --- | --- | --- |
| [Caltech Mechanical Engineering](https://mce.caltech.edu/academics/ugrad/abet) | 2009–10 至 2024–25 学年。SO、JR、SR (graduates)、Total。 | 44、36、40，合计 120。第三项原文含 graduates，单放 sr_graduates，不作为某秋的在读四年级。 |
| [Princeton Chemical Engineering](https://cbe.princeton.edu/about/accreditation) | 2021–22 至 2026–27 学年。Undergraduate Enrollment。 | Sophomores 51、Juniors 38、Seniors 25。已知三组相加 114。Degrees Awarded 空白。 |
| [Princeton Electrical Engineering](https://ece.princeton.edu/academics/undergraduate/accreditation) | 2019–20 至 2024–25 学年。同名表。 | 88、91、62。三组合计 241。59 个授予学位另列。 |
| [Columbia Chemical Engineering BS](https://www.cheme.columbia.edu/chemical-engineering/academics/bs) | 2018–19 至 2025–26。Enrollment and Graduation Statistics 注明学年初，年内可能变动。原表 '19'20 按相邻表头规范为 2019-20。 | 27、25、33，合计 85。 |
| [Columbia Electrical Engineering](https://www.ee.columbia.edu/content/objectives-and-stats) | EE Enrollment and Graduation Numbers by Year。2018 至 2026，未指明秋季。 | 2026 的 Sophomores 为 TBD，Juniors 73、Seniors 60，表列合计 133。不得由残差倒填 0。2025 的三项为 41、62、19，合计 122。 |

**来源分层**。Caltech 是可直接读取的官方 HTML，16 行均核对分项之和。其余四表来自公开检索索引中可见的学校原表，逐格转录于 2026-12-26。当时直接访问各页均返回 HTTP 403，未再次请求。无原文件摘要，单列 official_page_in_search_index 和选中值摘要，不作直接下载证据。人工复核时可用各链接的学校域名和表名查找相同的公开索引。Columbia 两表只读人数行，毕业计数与入学年份可能错列，未使用。Princeton 末列仅为 Degrees Awarded，不与人数相加。

`rows()` 保留 year_label、program、series、学校、年级及证据级别。reported_total 只取页面原合计。known_standing_sum 只在 Sophomores、Juniors、Seniors 三项都明确时求和，不包含第一年。progress_rows() 每专业年度一行。

`python -m university.census.faculty_detail.extension.abet_class check` 离线核对。`replay` 用 BeautifulSoup 重读 Caltech，并对其他四份索引记录离线校验，命令会输出两类名单。测试见同目录 test_abet_class.py。
