# 约翰斯·霍普金斯大学计算机科学主修与年级

[计算机系注册统计](https://www.cs.jhu.edu/academic-programs/program-enrollment-and-outcomes/)中 Enrollment by Program 下前两张表提供 2012–13 至 2026–27 的本科数据。第一表分 CS 理学学士第一主修的一至四年级，第二表分文学学士第一主修、第二专业、辅修的全年级总数。AY 为校方学年标记，未给普查学期、时点、年级认定门槛或新转入拆分。院系网页同时列出毕业生表，未纳入本数据。

|学年|BS 一年级|二年级|三年级|四年级|分项和|原总数|BA 第一主修|第二专业|辅修|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|2023–24|105|154|154|141|554|449|22|258|212|
|2024–25|79|120|129|159|487|487|空|空|空|
|2025–26|61|96|111|130|398|398|空|空|空|
|2026–27|54|74|111|124|363|363|5|117|84|

按学年逐次独立重加。15 年中仅 2023–24 差 105，全部四格保留原数，排除出可用于校准的分项。未假定校方漏列某年级或更改总数。第二表中间六个格子空白，照录未知。不能合并各类身份推算全校独立人数。

## 接口及重放

- `primary_rows()` 60 行，`count` 为刊载人数，`usable_count` 仅在该学年四项与总数相同才有值，共 56 格。可约束匿名模拟中的主修×学年×校方年级边际。各行不含真实请求或班次。
- `other_rows()` 45 行，39 项有数值。只为文学学士第一主修指定对应专业 ID，其他两类仅标学科与身份。所有年级保持空。
- `check_catalog()` 复核本地目录组织键和[BS](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/computer-science/computer-science-bs/)、[BA](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/computer-science/computer-science-ba/)学位名称。当前目录提供学科索引，历史培养方案是否一致仍未确认。
- `progress_rows()` 给出逐学年汇总。执行 `python -m university.census.faculty_detail.extension.hopkins_cs check` 离线检查，改用 `replay` 以 Beautiful Soup 从系网页原表重读，逐列对齐学年并核对每行两侧重复标签。测试见 `test_hopkins_cs.py`。
