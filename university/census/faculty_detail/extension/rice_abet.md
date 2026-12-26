# Rice 六个 ABET 本科学位项目在读数

[工程学院认证页](https://engineering.rice.edu/academics/enrollment-degrees-awarded/accreditation)引用校方发布的[按专业统计表](https://public.tableau.com/views/RiceUniversityPublicABETProgramsEnrollment/ABETUGEnroll.pdf?:showVizHome=no)，页末注明注册处普查资料。只取默认公开图表中的 2022–2026 年五次秋季，六个理学学士项目共 30 项。

|学位|2022|2023|2024|2025|2026|
|---|---:|---:|---:|---:|---:|
|BSBE 生物工程|77|100|85|75|86|
|BSChE 化工|57|46|50|59|88|
|BSCE 土木|32|37|48|57|48|
|BSECE 电气与计算机工程|94|92|103|125|147|
|BSMSNE 材料科学与纳米工程|14|20|20|15|23|
|BSME 机械|206|203|220|229|304|
|六项之和|480|498|526|560|696|

`rows()` 返回原项目、学位、专业键、学期、人数和直接来源。通过 `check_catalog()` 逐名对照目录中的六个理学学士学位和专业 ID，不与相近的 BA 或环境工程合并。此表无年级、转入情况、跨组去重规则或课程选择，不用总和代替工程学院人数或选课需求。

执行 `python -m university.census.faculty_detail.extension.rice_abet check` 离线校验。`replay` 使用 PyMuPDF 读取默认 PDF，按学年坐标与专业所在行提取数字，并与源文件中逆列逆行的文本流独立对照。`progress_rows()` 按五个秋季汇总。测试见 `test_rice_abet.py`。
