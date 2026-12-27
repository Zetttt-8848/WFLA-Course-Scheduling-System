# Notre Dame 应用数学与统计本科助教和联选课

[系级本科岗位页](https://acms.nd.edu/undergraduate/undergraduate-student-employment/)的申请链接标为 2026 秋。岗位说明本身未另标学期，不能用来核定本季实际招聘。只取教学安排，不读取申请表或个人资料。匹配[2026–27 本科课程目录](https://catalog.nd.edu/undergraduate/courses/acms/)，按 ACMS 五位号精确连接。

## 两种角色

- 10140 和 30440 列有本科助教。每个助教岗位通常固定每周与学生见面两次，每次两小时，另准备一小时。4 小时接触加 1 小时准备，与原文约 5 小时相符。见面在晚间，可能是周六或周日，会安排教室。没有公布各课实际人数、可用教室或时间窗。不能据此断言每门课只有一个岗位，或者把准备时间也算为教室占用。
- 另列 8 门批改课程。校方说明学生可自行安排工作时间，工时随班型和人数变化。没有把五小时的助教模板套给批改人员。下表所有主课均列入批改名单，另有 20620、30530、30540 三门 3 学分主课没有从同页读到联选要求。

## 双向核实的联选

每行主课 3.5 学分，附课 0 学分。代码分别读取两侧 Corequisites 并要求相互指向，不能因零学分删除附课。只给出课程层的搭配，未指明具体班号、会议次数或任何附课用了几名助教。

| ACMS 主课 | ACMS 附课 | 附课类型 |
|---|---|---|
|20220|21220|实验|
|20340|21340|实验|
|20550|22550|习题|
|20750|22750|习题|
|30600|31600|实验|

`rows()` 返回 15 个课号。`half_credit_units` 以半学分为 1 单位。`prerequisites_any` 保留简单或关系中的 33 个选项，每项单独记录是否明确允许同期修。20220 的五项中 MATH 10092 未写可同修，其余四项明写。空列表只表示该字段未列选项。20340、BIOS 40411、MATH 20340 三者标为最多修一个。20620、20750、30530、30540、30600 限 ACMS 或 Statistics 及其补充专业，30440 限工程学院。未见其他限制不表示可无条件选课。附课也不可替代主课的资格审查。

`bundles()` 仅以十门主课为索引，按需附上实验或习题课。`progress_rows()` 保留目录、岗位两种口径。原网页来源和选中事实摘要见同名 JSON。在线重读用 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.nd_acms check
python -B -m university.census.faculty_detail.extension.nd_acms replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_nd_acms.py
```
