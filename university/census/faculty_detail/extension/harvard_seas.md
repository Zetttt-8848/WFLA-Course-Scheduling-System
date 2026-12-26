# Harvard SEAS 本科新申报专业与工程在读人数

学院在申报活动中按各届公布的数据与 ABET 学位项目的学年在读口径不同，分别使用。`declaration_rows()` 保留届别、报道日期及原文能确认的申报年级。2027 届未用毕业年减三推断学籍等级。

|校方报道及日期|新申报|应用数学|计算机科学|工程合计|原总数减三组|
|---|---:|---:|---:|---:|---:|
|[2029 届](https://seas.harvard.edu/index.php/news/convocation-welcomes-four-new-energy-climate-and-environment-concentrators) 2026-11-10|421|137|131|147|6|
|[2028 届](https://seas.harvard.edu/news/community-engineers) 2025-11-21|404|145|128|131|0|
|[2027 届](https://seas.harvard.edu/news/place-everyone) 2024-11-27|407|118|177|112|0|
|[2026 届](https://seas.harvard.edu/news/stem-leaders-future) 2024-02-13|427|未知|未知|未知|未知|

2029 届 147 名工程学生包含机械工程 52 人，工程口径包含 A.B. 和 S.B.。标题另述 4 名能源、气候与环境新申报者，未据此断言这四人是否在三组外或用来分配 6 人差额。2026 届仅报道取整占比，未反推人数。

`enrollment_rows()` 读取 [Engineering Sciences](https://seas.harvard.edu/about-us/school-overview/accreditation-abet/engineering-sciences-sb)、[Mechanical Engineering](https://seas.harvard.edu/materials-science-mechanical-engineering/undergraduate-programs/concentration-information/abet) 和 [Electrical Engineering](https://seas.harvard.edu/electrical-engineering/undergraduate-programs/concentration-information/abet-information) 三个理学学士项目各六个学年标签下的二至四年级合计，均无单年级拆分。2025–26 三项分别为 85、98、55。电机工程一项写作 `202-23`，人数 34 保留，解析后的学年与可用数均为空，18 格中余下 17 格有完整学年。没有把毕业人数或其他学位项目合入在读数。

运行 `python -m university.census.faculty_detail.extension.harvard_seas check` 离线校验。改用 `replay` 以 Beautiful Soup 重读七个公开来源，检查字段和指纹。`progress_rows()` 给出四届和三个学位口径，测试见 `test_harvard_seas.py`。未获按学期的学生去重名册、跨项目归属或实际课程申请，不按比例拼接申报数和在读数。
