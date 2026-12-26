# UVA Arts & Sciences · 本科范围与选课阶段

- [2026 秋学院在读表](https://as.virginia.edu/enrollment-data) 的 College of Arts and Sciences 本科 10,835 人，Graduate School 的 1,246 人仅作对照。合计 12,081，与学院总表相符。校方整体为 26,474，含其他项目和非本科，不能取作全校本科人数。学院未给专业、学籍等级、跨院选课的交叉数。
- [Fall 2026 一年级指引](https://college.as.virginia.edu/new-students) 更新于 2026-07-21。累计要求 108 个学院学分。若没有等同本学院的转入学分，四年中来自 UVA 其他本科学校的学分最多 12。上限针对累计学分，不直接决定每学期跨院申请数。
- [新转入学生指南](https://college.as.virginia.edu/new-transfer-student-guide) 更新于 2026-12-18。学位按 120 学分、八个全时学期设计。标准学期负荷 15，保持全时的最低负荷 12。没有给出转入者个人获准抵免额或剩余学期数。
- [A&S 注册建议](https://college.as.virginia.edu/advice-selecting-and-enrolling-classes) 更新于 2024-06-01。开放注册前一般上限 15，开放后 18，19 起另需超额申请。保留页面更新时间，不认定其适用于所有年份或其他学校。

四个来源各自一行，均只用于核对口径。日期不同的规则不合并，也不作为实际学生负荷观察。数据见 [virginia_arts.json](virginia_arts.json)，按原文小标题和更新时间解析，附直接 URL、访问日和摘要。用 `python -m university.census.faculty_detail.extension.virginia_arts check` 离线复核，或切换 `replay` 用 BeautifulSoup 重读官网。测试见 test_virginia_arts.py。
