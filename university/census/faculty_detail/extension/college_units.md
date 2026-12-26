# Georgetown 与 Notre Dame 本科在读分项

[数据与来源摘要](college_units.json)只抽取本次范围内的校方单位统计，所有选值保留本页口径。另用[同校已归档的 CDS B1](../../cds_extension.json)和[学位状态细分](cds_entry.md)复核。学年、秋季截点、学院和学位状态分别保留。

|来源|公开分项|本科分项和|来源自列本科总数|CDS 2025 秋本科|比较|
|---|---:|---:|---:|---:|---|
|[Georgetown 2025 秋注册处统计](https://www.georgetown.edu/about/key-facts/)|8 个本科单位|7,908|本节未另列|7,908|分项和相等|
|[Notre Dame 2025–26 学年目录](https://catalog.nd.edu/undergraduate/general-information/academic-profile/)|6 个学院|约 6,793|8,934|8,950|学年数比秋季数少 16|

Georgetown 读取 Enrollment 部分，区分紧邻的新生申请录取及入学流量。分项包含 Qatar 的 537 与 Medicine 的 11，不能用于单一地理校区。按页面另列的研究生与专业学位数相加为 11,264，较 CDS 的 11,997 少 733。页面在 Graduate School of Arts and Sciences 注有 2026 年夏项目重组。差额原因不明，未将其归入任何单位。页面合并教职员工的数据未当成教师人数。

Notre Dame 的 Arts and Letters 标注为约数，分项和与学年总数相差约 2,141。这个近似差额恰与 CDS 首次和其他一年级合计数值相同，学年、秋季截点及总体并不相同。原文没有把差额列作一年级，保留未知，不分摊。学年目录未在本段给出按年级的学院交叉人数。

`rows("georgetown.edu")` 和 `rows("nd.edu")` 分别给 8 行和 6 行。加 `all_units=True` 保留 Georgetown 三个未列本科数的单位。未列项目返回空值。专业、授课班和学生层面的联合登记均未知，不能据此还原任何人的授课地点。

```powershell
python -B -m university.census.faculty_detail.extension.college_units check
python -B -m university.census.faculty_detail.extension.college_units replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_college_units.py
```
