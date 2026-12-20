# Brown 毕业群体的课程与修课年级

[Brown OIR Course Progression](https://oir.brown.edu/institutional-data/course-progression)合并 2024、2025、2026 三届本科毕业者过往的修课经历。课程可能跨多个学年；毕业专业也可能与修读时不同。这里没有特定学期在读学生的完整选课需求。

- [Course View](https://tableau.brown.edu/t/PublicContent/views/CourseProgressionDashboard/CourseView.pdf?:showVizHome=no) 默认 PDF 图中可见 8 门课的总修课人次。如 ECON0110 有 2,911 人次，MATH0520 有 2,209 人次。只取可见的完整课号与对应数字，未把这些课程视为全校清单。
- [Concentration View](https://tableau.brown.edu/t/PublicContent/views/CourseProgressionDashboard/ConcentrationView.pdf?:showVizHome=no) 默认毕业专业为 Computer Science，三届合计 808 名毕业者。图中有 14 门可读课程，包括修读 MATH0520 的 645 人和 CSCI0320 的 565 人。同一人可修多门课。校方另设小群体屏蔽，两组不能拼成名册。
- 两图共 19 个不同课号。以导出表原题名过滤 Full Course Name for Report，复核返回的原课号与题名，再读 First-Year、Sophomore、Junior、Senior 四列比例。Computer Science 只取明确对应毕业专业的百分数，核对导出表中两种同义列。CSCI1300 在 PDF 标题截短，保留图示 283 人，未获得可靠的占比。其他 21 组共 84 个比例，单位为百分数。分别以两张默认图所选课程的四根柱高核对整数显示。

## 不能把百分数直接换成人数

`controls.displayed_count_compatible_with_percent` 检查给定整数分母是否可能按原始精度产生四个百分数。对每格寻找最接近的整数比例，允许 0.000000001 个百分点的误差。21 个可核对组合都不相容。例如 CS 毕业群体中 MATH0520 的第一年占比显示 50.833333333%，与 645 人相乘约 327.875，不能作为精确人数。这里不推断校方百分比的内部计算分母。保留两套独立观察，无年度人数回填、归一化分摊或个人还原。

## 复核

`facts.course` 和 `facts.cs` 为图示计数，`facts[视图/课号]` 为四个百分数的十进制字符串。23 份数据来源、日期和摘要均保留在 `sources`。两个默认视图由相对位置匹配课号、人数、年级和柱高；若图形范围变化，检查会失败。重读需要 PyMuPDF。

```sh
python -m university.census.faculty_detail.extension.brown_progression check
python -m university.census.faculty_detail.extension.brown_progression replay
python -m pytest university/census/faculty_detail/extension/test_brown_progression.py
```
