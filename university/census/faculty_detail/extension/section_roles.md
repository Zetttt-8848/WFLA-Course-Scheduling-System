# Fall 2026 课表上的课堂岗位

2026-12-27 重新读取三个课程站，核对网页字段与前一日的快照。只保留每班的角色和计数。周时长是假设一周内各列出的日子均授课时的占用量。排课表上的岗位数不能转换成可用教师数。未核教师合同、代课权限、请假、批改时间或实际选课人数。

| 课号及原始记录 | 班数 | 需要占用教室的分钟 / 周 | 可从表内核对的课堂岗位 | 相应岗位分钟 / 周 | 同时出现的最多岗位 |
|---|---:|---:|---|---:|---:|
| [Cornell CS 1110](https://www.cs.cornell.edu/courses/cs1110/2026fa/info/sections/) | 22 | 2,200 | 20 个附班各列 1 个 Instructor | 2,000 | 2 |
| [CMU 15-112](https://www.cs.cmu.edu/~112/syllabus.html) | 21 | 1,270 | 19 个附班列 44 个 TA | 2,200 | 6 |
| [Princeton COS 316](https://www.cs.princeton.edu/courses/archive/fall26/cos316/precepts.html) | 3 | 150 | 3 个 Precept 各列 1 个 TA | 150 | 1 |

Cornell 两场讲课没有相同的人员字段，留空。22 个班均按当期 [CS 目录](https://classes.cornell.edu/api/2.0/search/classes.json?roster=FA26&subject=CS)、完整班号与时间核对。一个班原状态码为 C，仍留在表中。CMU 另有两项 Lecturer，每周共 320 岗位分钟。20 个班可关联往期同名教室，未将往期容量写成班额。表中相邻位置不证明联选。Princeton 所列的十个日期属于话题安排，未外推成全部班的实际日历。

~~~sh
python -m university.census.faculty_detail.extension.section_roles check
python -m university.census.faculty_detail.extension.section_roles replay
python -m pytest -q university/census/faculty_detail/extension/test_section_roles.py
~~~

离线检查会校验精确班号集合、时钟、房间重叠和署名岗位数。联网复查从三个课程页面重新提取字段。若授课表的显示方式改变，须重新核实岗位分隔格式。
