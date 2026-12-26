# 芝加哥大学新生优先顺序与分子工程人数

[学院 2026 秋首次预注册说明](https://college.uchicago.edu/new-student-advising/registering-autumn-courses)区分学生对学科类别的排序和各类别内对班次的排序。共八类，按兴趣申报，早提交没有优先权。首年学生首季需人文课程，普通负荷 3 或 4 门，对应 300 或 400 单位。校方建议多报备选课程和班次，未说明同一类别至多录取一门。页面同时写出 August 17–21 和无效的 August 221，截止日保留空值。不能把此处规则直接用于转入生或继续生。

[分子工程系本科问答](https://pme.uchicago.edu/academics/undergraduate-programs/faqs)另载两条建议路径。通常第一年同时修数学、普通物理、普通化学和人文序列，第二年秋开始工程主序列。分班进入 MATH 13100 时，建议第一年先修数学、普通化学和人文，第二年续修数学和普通物理，第三年进入工程主序列。问答无届别。序列同年不保证同季，未公布两条路径占比。

|校方原件|可复核量|缺口|
|---|---|---|
|[PME 概览单页](https://pme.uchicago.edu/sites/default/files/2026-10/PME%20One-Page%20Fact%20Sheet%20FY27_FINAL.pdf)|本科生 165，教师 45，其中包括 10 个联合聘任|FY27 取自文件名。无普查日、主修辅修拆分、学籍年级或实际授课人数，联合聘任已含在 45 内。|
|[2025 届典礼预告](https://pme.uchicago.edu/news-events/news/convocation-2025-meet-four-uchicago-engineering-graduates-poised-change-world)、[2026 届典礼预告](https://pme.uchicago.edu/news-events/news/convocation-2026-getting-ready-change-world)|分子工程本科主修分别 46、52|按各届单列，未核对实际授学位数，不能代入在读高年级、相减求留存或用于估算班级人数。|

运行 `python -m university.census.faculty_detail.extension.chicago_entry check` 校验，`replay` 用 PyMuPDF 和 Beautiful Soup 重读公开原件并比较选定值和文件指纹。单测见 `test_chicago_entry.py`。离线 `request_context()` 取两层意向结构与分班建议，`progress_rows()` 取五项摘要。尚无实际申请、抢课排序与教职员可用时段。
