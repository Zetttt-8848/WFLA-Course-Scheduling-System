# 安娜堡分班、联选条件和考试时刻

2026-12-20 复核密歇根大学 Ann Arbor 校区的公开资料。**只能核验 Comprehensive Studies Program（CSP）选择性项目的分班**。两期表都给 ECON 101 列出一组讲课和讨论班。校内经济学系还会开设其他班，不能由这两行估计全系供给、可注册人数或路径完成率。

## 两期课表

[4 月 30 日版](https://lsa.umich.edu/content/dam/csp-assets/course-lists/CSP%20Course%20List--%20Fall%202026.pdf)与[8 月 18 日版](https://lsa.umich.edu/content/dam/csp-assets/course-lists/CSP%20Course%20List%20-Fall-2026.pdf)分别有 75 个唯一 class ID，对应 76 条周时刻。两版 74 个 class ID 的已采字段一致。8 月表新增 COMPFOR 133-001，未再列出 ENGLISH 225-006。这不能证明英语课实际撤班。CHEM 130-400 的周一、三为 10:00–11:00，周五为 10:00–12:00，须按同一班的两个时刻处理。

8 月表 29 个课号，16 班由合作院系管理并为 CSP 预留部分席位，6 个讲课班须通过关联讨论班自动加入。程序对照第 3 页颜色键和每个班的课程列底色。没有醒目标记的 53 班仍在 CSP 表的适用范围内。**Mode 的 P、M 保留原值**，不能按[注册处 CODE 字典](https://ro.umich.edu/calendars/schedule-classes/key)把 P 当作主注册班。

| 经济学路径核对范围 | CSP 时刻来源 | 解释 |
|---|---|---|
| ECON 101 | 第 2 页。500 班 19162 周一、三 13:00–14:30。501 班 19163 周四 16:00–17:30 | 500 班为蓝底，须通过关联讨论班加入。表内同课仅列 501。两者的精确对应仍待核实 |
| MATH 115 和 116 | 第 3 页。分别列出 6 个、2 个讲课班 | 无各班容量、教室、实际可选人数 |
| STATS 250 | 第 3 页。116 班 13502 周二 13:00–16:00 | 只列实验班，讲课班缺失 |
| ECON 102、251、401、402、451、452、453、454，MATH 215、217 | 表中无记录 | 未取得本学期逐班时刻。215、217 只有考试安排 |

[两组件选课说明](https://csprod.dsc.umich.edu/htmldoc/eng/dftie/lsaa/htm/SB_SS_TwoComponentAdd.html)指出应核实 Related Sections 对应班号。不得用课号、编号相邻或钟点无冲突替代授权。[CSP 条件组](https://lsa.umich.edu/csp/current-students/courses.html)涵盖项目、学年、学分和转学条件。表列 8/3 起剩余座位再向所有 CSP 学生开放，开课后需许可。未列每一班适用的组、组配额或余量。CSP 300 两班另有同修 BIOLOGY 305 的明文要求。

[经济学系候补细则](https://lsa.umich.edu/econ/undergraduates/policies-and-procedures/waitlist-policy.html)中，400 级选修课按四项条件核验紧急组，组内再按入队先后。401、402、451、452 另按候补顺序。只有明确传入选修类别才判定紧急组。缺一项属性时保留未知，已知一项不满足时可排除。[系内问答](https://lsa.umich.edu/econ/undergraduates/faq.html)对 101 和 102 多讲课班及更换讨论班有额外限制，与 CSP 许可条件并列核对。[冲突规定](https://lsa.umich.edu/econ/undergraduates/policies-and-procedures/course-conflicts-policy.html)要求避免与其他课程重叠。不能凭系统可能允许覆盖就认为系里允许冲突。[统计系政策](https://lsa.umich.edu/stats/undergraduate-students/statistics-courses/waitlist---permissions.html)规定 STATS 250 的许可按实验班队列发放，24 小时未用则顺延。

## 期末考试分开计算

[注册处考试表](https://ro.umich.edu/calendars/final-exams/fall-2026)有 38 个常规周起点和 104 条特殊记录，后者含 3 个冲突备用场。备用场需有冲突并获许可。优先匹配特殊表中的课号和指定班号。常规表按本周首个讲课、研讨或习题课时刻查找，讨论和实验不能作为依据。ECON 101-500 按周一 13:00 得 12/15 16:00–18:00 的**模板候选**。MATH 116 与 215 的特殊考试都是 12/14 08:00–10:00，115 与 217 都是同日 10:30–12:30。不能据此假定同一学生实际兼修这些课。课程计划有调整的可能，无已实施考试或考室核验。

## 离线使用

```bash
python -m university.policies.michigan
python -m pytest university/policies/test_michigan.py -q
```

```python
from university.policies import michigan as m
print([r for r in m.meetings() if r["course"] == "ECON 101"])
print(list(m.required_links()))
print(m.waitlist_policy("ECON 401"))
print(m.exam_for("ECON 101", first_meeting="M", begins="13:00", component="LEC"))
print(list(m.progress_rows()))
```

[两版字段和考试表](michigan-fall.json)含检索日期、页数定位、原件链接和 PDF 摘要。记录键为学期、更新日、class_id，拆成周时刻后另有 interval_index。sections() 每班一条，meetings() 每个时段一条。默认 8 月版。未保留师生身份。未证实的日期、教师、教室、班额、学分、联选和资格为 null。学期校历推演不代表班级实际授课日期。[规则索引](michigan-rules.json)保留一般规定、当期规定和采集状态。可选重新采集依赖 requests、beautifulsoup4、PyMuPDF，只提取两份公开项目表和考试表，输出文件须不存在。

```bash
python -m university.policies.michigan_source tmp/policies/umich-public-recheck.json
```

## 注册处表的证据缺口和可选适配器

[注册处目录](https://ro.umich.edu/calendars/schedule-classes)给出当期全部班、开放班的 CSV 与 PDF 链接。本次直连四份均返回 403，未取得表头，也未通过登录访问 Atlas。没有由开放名单推断实时余量。独立适配器 michigan_csv 只用**构造的测试行**检验过列映射。无法保证与尚未取得的文件格式兼容。若本地已有可合法使用的 Ann Arbor 全班 CSV，可核对版次、实际表头和下载日期后离线复核，不能传入开放班子集。

```bash
python -m university.policies.michigan_csv FA2026.csv --edition umich-ann-arbor-FA2026-all --retrieved 2026-12-20 --headers headers.json
```

示例映射如下。字段名称来自注册处缩写说明和示例约定，具体 CSV 仍需核对。默认严格读取 UTF-8。可将 time 换成 start 和 end 两列。时间采用 24 小时制或两端均带 AM/PM。可选日期使用 ISO 格式。可选班额仅对应明确的教学班上限。代码字段须分开，不按合并文本猜测。适配器只选 14 个精确课号。默认只显示核对数和上表 ID 的匹配情况。可用 --output 指定新建的本地文件保存白名单字段。不要把原始资料或本地导出推送到仓库。

```json
{"subject":"SUBJECT","catalog":"CAT #","class_id":"CLASS #","section":"SEC","component":"CMP","days":"DAYS","time":"CLASS TIME","credits":"CR"}
```
