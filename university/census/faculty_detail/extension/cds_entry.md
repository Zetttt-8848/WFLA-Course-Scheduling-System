# 2025–26 CDS B1 本科在读与入学身份分项

沿用[首批 26 校校方来源](../../cds_sources.json)、[增补 5 校](../../cds_extension_sources.json)的同一版本，重新读取 B1。此前只保存本科全日制与非全日制合计，本次在各自分母下拆出以下四组。未读入个人记录或人口学分列明细。

|非合计字段|CDS B1 口径|
|---|---|
|first_time_first_year|攻读学位且首次入学的一年级|
|other_first_year|其余攻读学位的一年级|
|other_degree|其他攻读学位者，无法拆成年级|
|other_for_credit|其余修读学分课的本科生，不以此判断转学生或旁听者|

`rows("berkeley.edu")` 返回全日制、非全日制各四个 (身份基础, 分组, 人数或 None)。31 校 248 个位置，219 个有公布数字，29 个整行空白、横杠或没有对应行，21 校八格完整。完整的公布小计仍可独立取用。只要同类分组有一个时制没有数字，`summary(school_id)` 对该组合计返回 None。其余已列分项和须对齐校表，不能利用“总数减其他项为零”补齐。对原表有部分列空白而有其他分列数字的行，仅汇总可见分列，并以同页学位合计和原归档时制合计复核。年度入学分类、在读等级和课程修读量属于不同层面。

## 口径核验

- [Berkeley 官网页](https://opa.berkeley.edu/campus-data/common-data-set)所列[公开工作簿](https://docs.google.com/spreadsheets/d/1INsGFH6MhaO-MFMBZ1Dngcn84FeN-hc0BLS0-v8TL_k/edit)的 CDS-B 表。四组全日制分别为 6,654、246、24,757、254。非全日制为 33、8、1,422、139。学位合计 33,120，其他学分生 393，全体 33,513。[UC 2025 秋校区人数](../../uc.json) 33,122，减全体为 −391，减学位合计为 +2。差异是否来自统计边界仍未证实。该表不提供 2026 春学分、分班或联选人数。不可合并不同截点。
- CMU 只取 B 表，Pittsburgh 和 Doha 两行首次入学合并以匹配原合计。Columbia 按列报范围，非学位合计中可含其他项目学生。Penn 的传统项目范围、不同学校是否计入双注册，均须依原表处理。Rice 横排小计只校验一次。UCSD 非全日制行标签区正文中的 49 在计数列以外，其他学分生留空。Georgetown 在同行分列中只填一个 1，保留该人。
- 学校域名关联而非排序。源版本、B1 页号或表格、校方日期口径见 [JSON](cds_entry.json) 内 sources，`observed_sha256` 是已存校方文档摘要，`accessed_utc` 为本批读取日，首次下载日期见前述来源表。BU、Caltech、Tufts 只取版次，后两校有编码异常。USC 页眉写 2024–25，B1 问题写 2025，结果带冲突标志。其余只采用表内 2025 时间信息，除明确指定日期外不把 10 月 15 日视为实测日。
- PDF 只读 B1 指定页。代码中数字定位为未旋转 PDF 文字上沿点坐标，每个时制按四分项及两小计的原始顺序，缺席行标记 None。并排表以校别确定列宽，读取前锁定文件指纹。Excel 只读指定页缓存值及标签，不执行工作簿代码。已用本机原始归档重读。新抓取 PDF 如有变更即停，动态工作簿在标签与所取分组一致时单列包变动。

```powershell
python -B -m university.census.faculty_detail.extension.cds_entry check
python -B -m university.census.faculty_detail.extension.cds_entry replay --cache tmp/census
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_cds_entry.py
```

重读需 PyMuPDF 和 openpyxl。移除 `--cache tmp/census` 可直接读取校方公开文件，无本地写入。独立 `progress_rows()` 输出 31 个分母核验结果。
