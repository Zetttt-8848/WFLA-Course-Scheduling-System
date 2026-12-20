# 按专业核对的 41 校累计覆盖，第 3 版

本版保留[第 2 版](../expanded/README.md)的 4,332 个目录主条目和 4,178 个扩展单位对应，新增三校资料。按学校和 program_id 去重。样表中按页或原表区分路径，某年出现一个课号就可证明该年有课号记录，未验证学生实际选课、课程开设、资格或整套方案毕业可行性。

| 指标 | 旧 ID 数 | 新 ID 数 | 有正例学校 / 已检查学校 |
| --- | ---: | ---: | ---: |
| 有专业证据 | 2,988 | 3,071 | 41 / 41 |
| 具名课程清单 | 1,972 | 2,016 | 25 / 26 |
| 培养样例 | 946 | 984 | 23 / 30 |
| 同一样例至少一年带课号 | 629 | 667 | 20 / 30 |
| 同一样例一至四年各有课号 | 354 | 365 | 15 / 30 |

[校级矩阵](coverage.json)中仍有 1,261 个 ID 未找到本范围内的关联证据，2,087 个 ID 有资料但没有相应样表。null 为当前来源未测量，0 为检查范围内未匹配。原有目录校区、衔接路径与部分索引级证据的限制保留。

- [UCLA](../tassels/README.md) 新增 36 个 ID 的 63 张 2024 秋季历史样表，9 个 ID 同一表四年各有课号。没有年级的额外栏未计入。存在学分异常的四张图仍可作字面证据，实验查询默认排除。
- [USC](../viterbi26/) 2026 年招生资料 33 张图，24 个目录 ID，与此前资料合并后净增 AI 1 个 ID。AI 完整表有课号的年份为 1–3，三个方向分别有 3–4 年，不跨图拼成四年。四年新增的是 Electrical and Computer Engineering (BS)。不处理 BMEL 两格未定学期项目。
- [Vanderbilt](../vanderbilt/README.md) 文理学院 46 个 ID 全部有专业要求页。44 个至少有一个变体列出两个不同课号。六张 AXLE 通识时期样表只对应一个 BCB 专业。真实需求分布仍待核验。

```powershell
python -B -m university.catalogs.pathways.reach3.coverage --deep
python -B -m unittest university.catalogs.pathways.reach3.test_reach3
python -B -m university.catalogs.pathways.reach3.coverage --school usc.edu --title Artificial --metric sample_with_four_year_codes
```

`school_rows` 返回统计和逐指标逐 ID 的支持链接，`query` 保持未检查时为空值、检查未匹配时为空列表。每校 `supplements` 保留资料层对应的适用期及工件路径，单个专业实际来源看 `sources`。增量只计被验证的口径，培养样表不自动折算为要求清单。
