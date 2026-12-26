# Berkeley 经济系 170 个讨论日期的独立核验

[先前表](berkeley_econ_current.md)已核 27 个讲授和 3 个原本超登记的讨论主页。其余 170 个讨论的关联面板列有周几、时段和地点，但没有起止日期。本次沿面板所给公共详情链接逐一读回，另存[新增 170 个选值及其来源](berkeley_econ_dates.json)。所有 200 个班次都有自己的页面。独立讨论页的课程、班号、组件、学期、模式、登记、展示限额、空位、候补、候补上限、周几、时刻和教室均与先前关联面板一致。

- 新增请求窗口为 2026-12-26 05:22:00 至 05:49:04 UTC。官方数值有效时刻仍未知。新增页面按 CCN 对应到原讲授，未复制主课日期。首批 30 个主页及两份旧快照均保持不变。
- 27 个讲授和 173 个讨论的独立网页都列 2026-08-26 到 2026-12-11。结合[校方校历](https://registrar.berkeley.edu/wp-content/uploads/UCB_AcademicCalendar_2026-27_a11y.pdf)与库内常规教学日范围，保留到 12 月 4 日，剔除 9 月 7 日、11 月 11 日与 11 月 25–27 日。新核的 170 个讨论若按周几外推至 12 月 11 日，另有 223 个常规学期以外的名义时段，这里均不计入。
- 对这 170 个班次分别用旧版常规学期假设与新范围取交集。按 CCN、日期、标记开始、教学开始、恢复 SIS 分钟后的结束与教室比较，两侧均有 3,013 条，增加 0、删除 0、改变班次 0。两组排序事件规范 JSON 的 SHA-256 均为 `e98304c79aa9f1baf09c90818309b7b85c572b53a5bbec58afeee96107cbe483`。该比对复核常规课表输入，每日实际授课、临时取消、出勤、考试与复习时段仍未经核验。

`class_rows()` 提供 200 行，保留原登记来源，另给起止字段的独立来源和取数时刻。`compare_v1()` 离线重算上述两组事件。常规检验无需联网。重读使用 BeautifulSoup，补查一例复核原始摘要。若去掉 `--ccn` 则读完 170 页，串行间隔至少六秒。遇权限拒绝请停止。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_dates check
python -B -m university.census.faculty_detail.extension.berkeley_econ_dates replay --ccn 21901
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_dates.py
```
