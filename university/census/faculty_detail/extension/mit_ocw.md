# MIT 过往开课的人数、组成与教学分工

从 MIT OpenCourseWare 的 Instructor Insights 选取 9 个标为本科或本科研究生混合、明确列出学期和人数或界限的教学案例。使用的是校内班级介绍，未引用在线访问量。样本按可读性选取，偏向人文社科。没有得到 2026 秋的实际全校课号 × 年级 × 人数分布。这些学期的数字仅能核对教学形式和规模。

| 学期及课号 | 选课人数 | 每名学生通常每周课程组成 | 学期排入课堂总分钟 | 每周预计总学习小时 |
|---|---:|---|---:|---:|
| 2025 秋 [14.12](https://ocw.mit.edu/courses/14-12-economic-applications-of-game-theory-fall-2025/pages/instructor-insights/) | 111 | 2 × 90 分钟讲授，1 × 60 分钟习题课 | 3,120 | 12 |
| 2025 秋 [14.03](https://ocw.mit.edu/courses/14-03-microeconomic-theory-and-public-policy-fall-2025/pages/instructor-insights/) | 33，混合硕士 | 2 × 90，1 × 60 | 3,360 | 12 |
| 2025 秋 [SP.248](https://ocw.mit.edu/courses/sp-248-the-neet-experience-fall-2025/pages/instructor-insights/) | 10 至 20 | 课堂共 60 分钟，未给次数 | 未知 | 3 |
| 2024 秋 [21M.011](https://ocw.mit.edu/courses/21m-011-introduction-to-western-music-fall-2024/pages/instructor-insights/) | 49 | 2 × 90，2 × 60 | 3,900 | 12 |
| 2024 秋 [21H.151](https://ocw.mit.edu/courses/21h-151-dynastic-china-fall-2024/pages/instructor-insights/) | 35 名注册生，另有旁听 | 2 × 90 | 2,340 | 12 |
| 2024 秋 [CMS.621](https://ocw.mit.edu/courses/cms-621-fans-and-fan-cultures-fall-2024/pages/instructor-insights/) | 少于 10，三校混合 | 2 × 90 | 2,160 | 12 |
| 2024 秋 [21L.434](https://ocw.mit.edu/courses/21l-434-the-science-fiction-of-freedom-fall-2024/pages/instructor-insights/) | 少于 10 | 2 × 90 | 2,340 | 12 |
| 2024 春 [21G.111](https://ocw.mit.edu/courses/21g-111-chinese-calligraphy-spring-2024/pages/instructor-insights/) | 20 | 1 × 180 | 2,340 | 未知 |
| 2024 春 [24.220](https://ocw.mit.edu/courses/24-220-moral-psychology-spring-2024/pages/instructor-insights/) | 10 | 2 × 90 | 2,340 | 12 |

每学期课堂总分钟按各组件列出的总次数乘每次分钟数后相加。预计总学习小时含课外时间，由授课者估计，不能解释为实际出勤、学分数或学生完整课表。14.03 与 CMS.621 同时标为本科和研究生。其余虽标本科课程，仍不能由此断定每个选课者均是本校学位本科生。定性年级说明保留在 `scope`，不拆分成估算人数。

## 可核验的一例教学分工

[21M.011 教学介绍](https://ocw.mit.edu/courses/21m-011-introduction-to-western-music-fall-2024/pages/instructor-insights/) 明确给出 2024 秋一人主讲并带一组习题课，另一人带两组习题课。[课程大纲](https://ocw.mit.edu/courses/21m-011-introduction-to-western-music-fall-2024/pages/syllabus/) 独立列出周频率、时长并明确讲授和习题课都要求到课。大纲中的两条教学轨道与三组习题课属于不同口径。

- 三组习题课，每组上限 18。按文中上限相加为 54，较该课公布的 49 人多 5。没有各组实际人数或限选情况，无法推断有 5 个可直接注册的空位。
- 一名学生按一组计算的周排课量为 300 分钟。按文中分工与周频率，两种授课角色本课各承担 300、240 分钟，合计 540 分钟。讲授场次只记一次。该量未覆盖其他课程、备课和咨询，不能作为教师个人可排时间或校级平均值。
- 开课人数、讨论组上限与分工限这份历史教学资料。未将其写入任何 2026 年约束。

## 数据和核验

`mit_ocw.json` 每个课号的 `enrollment` 依次为精确人数、含端点下限、含端点上限、不含端点上限。未知位置为 null。每个 `weekly_components` 三元组给周次数、单次分钟、整学期总次数。对 7 门另有结构化频率的 syllabus，逐组复核周次数和时长。SP.248 未见可核时长的单列 syllabus，21G.111 大纲未见同格式频率，两门仅用教师介绍。

```bash
python -B -m university.census.faculty_detail.extension.mit_ocw check
python -B -m university.census.faculty_detail.extension.mit_ocw replay
python -B -m unittest university.census.faculty_detail.extension.test_mit_ocw
```

联网复核需要 BeautifulSoup 4。离线验证和 `mit_ocw.progress_rows()` 只用标准库。原页与抽取后数字资料分别留摘要，逐条校验课程标签、学期、范围和限定词。
