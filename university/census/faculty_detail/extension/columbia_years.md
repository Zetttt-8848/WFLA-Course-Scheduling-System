# Columbia Engineering 三个本科专业的在读年级

本表补 [abet_class](abet_class.md) 尚未收录的三个 BS 专业。每份学校网页的公开检索索引可读 2018 至 2023 的六列。每列取 Sophomores、Juniors、Seniors 和原合计。以下仅列末年。

| 官方表 | 二年级 | 三年级 | 四年级 | 原合计 |
|---|---:|---:|---:|---:|
| [Biomedical Engineering](https://www.bme.columbia.edu/biomedical-engineering/academics/bs) | 40 | 57 | 54 | 151 |
| [Mechanical Engineering](https://www.me.columbia.edu/academics/undergraduate-program-1) | 55 | 70 | 80 | 205 |
| [Earth and Environmental Engineering](https://eee-seas.ias-drupal7-content.cc.columbia.edu/academics/undergraduate-program) | 6 | 13 | 19 | 38 |

**边界**　Biomedical 仅说明截至 2023 秋。其余年份或专业未据此补季节。Mechanical 和 Earth 的 Graduates 另表延至 2024 年，绝不平移成同期在读数。18 列逐年级相加均与原总数相等，第一年仍为未知。专业间重叠、转学生、实际联选、当期人数均未给出。不能将三组并成全校人数或据以推及 2026 年。

**证据级别**　2026-12-26 只使用公开检索可见的校方表。Biomedical 与 Mechanical 直读返回 403，Earth 页面是校方旧站的公开索引。未取得原始 HTML 摘要，`observed_sha256` 为空。按站点联合检索 `site:columbia.edu "Sophomores" "Juniors" "Seniors" "Enrollment" "Graduates"`，逐校内页提取带年份的表。随后以各专业英文名分别检索，按年列独立记录与首轮行解析核对。两次读取属于同一单位的同一来源。

**接口**　`rows()` 给出 18 个专业年份以及分级人数和来源。`progress_rows()` 给出同数历史参考行。离线检查核对选中数字的摘要、第二次转录和原合计。若重新从公开索引读取，将每个专业的完整年份、二至四年级和合计以竖线分隔的 UTF-8 表格分别提供给 `replay`。重读不向学校发请求。选项顺序不影响检查，缺列、缺数、重复表或合计对齐但年级互换均会失败。

```powershell
python -B -m university.census.faculty_detail.extension.columbia_years check
python -B -m university.census.faculty_detail.extension.columbia_years replay --me me.txt --bme bme.txt --eee eee.txt
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_columbia_years.py
```
