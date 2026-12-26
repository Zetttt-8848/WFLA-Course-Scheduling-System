# Carnegie Mellon University · 2026 秋新生、在读与转入

[校方 CDS 总目录](https://www.cmu.edu/ira/CDS/)的 2026–27 分卷。

- [更新版 B1、B2](https://www.cmu.edu/ira/CDS/pdf/cds_2026-27/cds_2026_b_updated_enrollment_and_persistence.pdf)（印刷页 3–4）。2026-09-15 在读人头。B1 每行六栏按前三、后三求全时与非全时数。先核每一原列加和，仅留两列。full_part 依次为 Pittsburgh 首次入学一年级、Doha 首次入学一年级、其他学位一年级、其他学位本科、其他修读学分本科。两个首次入学组均为学位生。后三组不拆校区。degree 为前四行的学位小计，undergraduate 为五行小计。另核研究生和全体合计。B2 首列仅 Pittsburgh，其余两列才含全部校区。
- [C1](https://www.cmu.edu/ira/CDS/pdf/cds_2026-27/cds_2026_c-first-year-first-time-admission.pdf)（页 6）仅 Pittsburgh。pittsburgh_counts 依次为申请、录取、全时注册、非全时注册。注册总数与 B1 对平，原分栏不一致，保留不一致标志且不拼接分栏。
- [D2](https://www.cmu.edu/ira/CDS/pdf/cds_2026-27/cds_2026_d-transfer_admission.pdf)（页 14）学位转入的申请、录取和注册人头。D2 未单列校区。新转入 53 人为独立流量指标，不另加到本科 7,780 人，也不假设这 53 人都进入某年级。D3 另指秋、春可转入，视学院而定。

`rows()` 仅提供 B1 的十格，零值均来自原表。校区空值表示该组未拆校区。年级二至四、专业、双专业、跨校区选课和教师可用性均未知。入学申请并非选课请求，不能用本表定义需求分母。数据只用于校验部分人数边际。来源 URL、读取日期及摘要在 JSON 的 sources 中。

`python -m university.census.faculty_detail.extension.cmu_entry check` 离线核验。`replay` 用 PyMuPDF 重新解析校方三份 PDF，比较提取值和来源。测试见同目录 test_cmu_entry.py。
