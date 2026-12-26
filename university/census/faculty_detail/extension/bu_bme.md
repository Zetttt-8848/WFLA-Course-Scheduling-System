# Boston University 工院四年级与 BME 教学统计

统计来自 BME 部门各年度报告中标明 Enrollment for AY 的本科表。只使用人数、课程数、汇总学分与教师口径，不保留名册、原图、原始文件。以下页码是 PDF 物理页。

|适用学年及校方表|BME 四年级，依次为 Freshman、Sophomore、Junior、Senior|工院同顺序，已含 BME|BME 课程数 / primary faculty / 学生学分时|
|---|---|---|---|
|[2014–15 第 26 页](https://www.bu.edu/eng/files/2018/07/BU_BME-Annual-2015.pdf#page=26)|192 / 128 / 128 / 125|438 / 395 / 374 / 329|该表未取|
|[2016–17 第 25 页](https://www.bu.edu/eng/files/2023/12/bme-annual-2017.pdf#page=25)|186 / 165 / 161 / 116|413 / 419 / 431 / 399|63 / 36 / 8,865|
|[2020–21 第 26 页](https://www.bu.edu/eng/files/2026/05/BME-AR-2021.pdf#page=26)|118 / 140 / 135 / 146|321 / 399 / 443 / 449|84 / 39 / 10,573|
|[2021–22 第 26 页](https://www.bu.edu/eng/files/2026/05/BME-AR-2022.pdf#page=26)|189 / 129 / 131 / 139|500 / 366 / 383 / 477|89 / 40 / 10,101|
|[2022–23 第 26 页](https://www.bu.edu/eng/files/2026/05/BME-AR-2023.pdf#page=26)|178 / 169 / 118 / 137|509 / 502 / 335 / 406|70 / 42 / 9,939|

[2024 版第 26 页](https://www.bu.edu/eng/files/2026/05/BU-BME-AnnualRept_2024.pdf#page=26)表内仍标 2022–23，和 2023 版重复，作为复核，不记为新年度。2016–17 明示 36 名 primary faculty 当年授课。其余教学面板只以 primary faculty 为标题。课程数没有逐门合教权重、教师可用时间、班容量或工作 FTE，学生学分时没有拆出仅本科生所修的部分，不除以本科在册数估算个人修课量。

## 导入与复核

- `rows("2022-23")` 产出 (年级, BME 或工院减 BME, 人数)。先在同一来源内逐年级作差，八组互斥，合计 1,752，其中 BME 602。其余专业、未申报和双专业不能由差数拆开。`teaching(year)` 返回独立年度教学面板。未覆盖年份报错。`progress_rows()` 每学年只报一次。
- `bu_engineering` 为另一份 [UPO 全工院 Fall Mid-Semester I](https://www.bu.edu/eng/files/2022/09/2020-21-UPO-Annual-Report-WEB.pdf#page=14) 统计。2014–15 和 2016–17 同年合计均核平。2020–21 部门表 BME 539 和工院 1,612，相对工院秋季 538 与 1,625 的差额分别为 +1 和 −13。取数日期或范围偏差原因未证实，保持两套独立总数。不可从两表联接推断其他专业的年级分布。后两个学年无同版 UPO 对照，保持空。
- 2015 版读取文本层并重算分列合计。另五份表嵌为图像，固定转录人数并用图像二进制 SHA-256 限定版本。转录先在本机对数值列识别、重排复核，再按四年级、两小列合计、外部总数及公布百分比交叉核对。2020–21 BME 一年级合计使用表内两小列和 57+61，2022–23 工院总数使用 604+1,148。上述两个合计格在原转录中均留空并保留分列和，不能视作识别出的印刷数字。所有年级分组均有同表直接信息。复跑对图片只做哈希校验及算术复核，不重新运行识别器。图变即停，需人工对表。课程数和学分时另从文本层读取。若 PyMuPDF 版本改变导出字节，同样需重新核实。

```powershell
python -B -m university.census.faculty_detail.extension.bu_bme check
python -B -m university.census.faculty_detail.extension.bu_bme replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_bu_bme.py
```

在线复跑需 PyMuPDF，依次获取六份校方 PDF，各限制 11 MB，离线复核只读两批 JSON。
