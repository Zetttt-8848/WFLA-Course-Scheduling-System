# UW–Madison · 两组历史同期共修报道

这是校方报道的整组同修人数。班级、课程对和校级的完整选课记录均未取得。各组统计不含其他学生，无法识别同班研究生、旁听、期中退课或未满足请求。不可把当时人数外推到 [2026 秋的 66 个项目](wisconsin_figs.md)。

|学期|来源与口径|同修的三门课|人数|
|---|---|---|---:|
|2020 秋|[校方新闻](https://news.wisc.edu/native-november-in-new-first-year-interest-group-students-connect-with-the-land-through-indigenous-lens/)，11 月 17 日说明本组该秋季首次开设、组内全员登记三门课，另两处提到组内人数|Educational Policy Studies 150、American Indian Studies 301、Environmental Studies 126|15|
|2024 秋|[心理系报道](https://psych.wisc.edu/news/first-year-students-explore-language-learning-through-small-seminar-in-psychology/)，图注注明 2024 秋，正文明确共同完成三门|Language and the Human Experience、Biological Anthropology、Linguistics，三门均无已核实班号或课号|20|

2020 年报道还说明主课每周两次，并提到两位共同任教者。未核定每次时长、师资是否全程共同出席、机构归属或可排工时。没有提取姓名。新闻中的课号按文中原样记录，未由现行目录反推历史别名。

每组三门，故各组内学生分别产生 45 和 60 次课程对共选。这里是将同一组三门按无序对展开，不能当作 45 和 60 名独立学生。每个课程对只能验证组内人数，仍可能有组外学生同修。程序接口 `pair_rows()` 在 shared_group_size 给出报道的组内规模，independent_pair_total 保持 null，basis 分清登记和完成。

```
python -B -m university.census.faculty_detail.extension.wisconsin_history check
python -B -m university.census.faculty_detail.extension.wisconsin_history replay
python -B -m university.census.faculty_detail.extension.wisconsin_history compare --text psychology.txt
python -B -m pytest university/census/faculty_detail/extension/test_wisconsin_history.py -q
```

replay 仅重读 2020 新闻。心理系页面在直接请求时返回 HTTP 404，本批用校方原网页的公开搜索索引文本核对，原文件摘要未知。可选 compare 接收包含三门课、人数和学期图注的 UTF-8 摘录，此次已实际核对。两篇均为新闻层面的证据，无法独立重算注册分母。
