# UVA 工程本科年级表与培养路径的连接检查

**可以连接专业身份，无法由此还原或校准 2026 秋实际选课申请量。** 现有资料可用来核对历史专业 × 学籍等级 × 全时/非全时边际。没有匿名逐门志愿、选修替代组、已获学分、校区、转入资格、同年级不同路径人数或逐学期课程请求。此处未将年度人数作为当期申请数、上界或下界。

## 本地证据链

[学校汇总表与年级表](virginia_engineering.md)源于公开检索可读的学校页面和表格，未取得原文件。按工程学院唯一 unit_id、原目录 program_id 和专业全名与[工程模板](../../../catalogs/pathways/uva_engineering/README.md)、[化工模板](../../../catalogs/pathways/uva_chemical/README.md)复核。唯一名称规范化为把 Materials Science & Engineering 中的 & 写为 and。学位取校方汇总明确写明的 BS，未写明的两项保持 unknown。原目录学位、校园字段仍按原值保留。

| 年级表键 | 工程路径键 | 同专业样例的适用范围 |
| --- | --- | --- |
| Aero、MechE | ae、me | 2029 毕业班，只有顺序，未给样表内的年级和季节对应。 |
| Systems | sys | 2030 毕业班起，微积分一路径，只有顺序。Class of 2030 的学院新生数未按 Systems 划分。 |
| BME | bme | 2025 秋起，按年级和左右栏，不能据此推定秋春。年级人数止于 2024–25 学年。 |
| MSE | mse | 2023-08 历史样表，两种 2090 修读时点及独立转入模板。顺序、季节与学籍年级不能互推，转入人数也未按专业发布。 |
| EE | ee | 旧流程图有年级、季节，未署年，与学位页冲突。 |
| ChE | chem | 三个 2023-11-17 示例有年级、季节。加速样例仅列顺序并另有前置学分要求。四者均未给出适用届别，医学预备辅导不增加专业。 |
| CS、Civil、CPE、EngSci | cs、ce、coe、es | 此批没有可配的学期样表。CS 对应工程 BS，不合并 BA。EngSci 停止收新生，仍保留既往登记。 |

11 个专业全部匹配。七个有模板，共 12 份。每个原始单元只输出一次，candidate_path_ids 列举同专业样例，不产生一对多的人数膨胀。selected_path、入学及毕业届别、学期、个人转入状态、course_requests 均保留 null，use_as_actual_demand 恒为 false。即使原表合计平衡，也不能凭数字相同把不同时间或身份的统计关联起来。三个学年共有 192 格，其中原行完整且合计一致的 177 格可用于历史结构诊断。

`python -m university.census.faculty_detail.extension.virginia_link check` 离线核对。参数 `replay` 从本地已冻结目录、两批模板和年级表重建全部键及模板摘要。参数 `rows` 输出逐格对照。progress_rows() 给出按学年对齐的专业与历史可核单元数。测试见 test_virginia_link.py。
