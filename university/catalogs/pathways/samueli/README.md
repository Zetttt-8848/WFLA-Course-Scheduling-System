# UCLA Samueli 培养表与拟开课学季核对

**两份示例仍引用同一门已撤销课程。** 2026 年 12 月 20 日查阅 [Samueli 学位说明](https://www.seasoasa.ucla.edu/major-and-minor-requirements/) 所连的 [航空方向](https://www.seasoasa.ucla.edu/curric-24-25/76-aero-aero-cur-24.html) 与 [航天方向](https://www.seasoasa.ucla.edu/curric-24-25/77-aero-space-cur-24.html) 时，两处高年级第 3 学季均列 MECH&AE 157A。[机械与航空航天系 2026–27 拟开课表](https://www.seasoasa.ucla.edu/mae-course-term-offerings/) 第 33 行明确该课从 2025–26 起撤销，另指向 157D/E 的毕业设计说明。两个方向共用一条撤课通知，未把新课擅自替入旧表。

另一例说明有必要逐页检查。入口仍提醒生物分子方向的 CH ENGR 104D 应从秋季改到冬季，当前所连的 [培养表第 53 行](https://www.seasoasa.ucla.edu/curric-24-25/81-chem-biomol-cur-24.html) 已列在第四年第 2 学季。[化工系第 15 行](https://www.seasoasa.ucla.edu/course-term-offerings/) 列冬季、春季，两页对应。

## 观察范围

学校入口提供的 14 份传统 HTML 表对应 8 个本科项目，含多个方向。链接路径为 curric-24-25，适用年份按入口各标签分别保留，不设统一入学届别。学季按原表的 1st、2nd、3rd 记录。对照时暂按秋、冬、春对应，只比较**学季位置**。不同年级的样例位置均以 2026–27 同一份拟开课表为参照，不据此预测未来年度或断定实际注册成败。

按院系列出的 [化工](https://www.seasoasa.ucla.edu/course-term-offerings/)、[土木](https://www.seasoasa.ucla.edu/civil-term-offerings/)、[计算机](https://www.seasoasa.ucla.edu/cs-tentative-offerings/)、[电子与计算机](https://www.seasoasa.ucla.edu/ee-course-term-offerings/)、[材料](https://www.seasoasa.ucla.edu/materials-science-and-engineering-course-offerings/) 和 [机械与航空航天](https://www.seasoasa.ucla.edu/mae-course-term-offerings/) 6 页共 297 行、293 个不同课号。重复行保留。拟开课表不含已核验的班次、上课时间、容量或课位。未将字体颜色、外系开课或跨列等同于本系开放。需复查颜色、脚注、名额和实时更新。

| 逐格统计 | 位置数 |
|---|---:|
| 14 张表、168 个学季中有学分位置的行 | 596 |
| 无可解析的完整课号 | 171 |
| 多课号、斜杠或并列备选，暂不比对 | 64 |
| 院系拟开表找不到唯一同名行，细分为 172 个无匹配、12 个多匹配 | 184 |
| 恰有一个课号及一条拟开行，保留为可比位置 | 177 |
| 其中对应学季明确列名 | 165 |
| 其中附带限制或其他标记待核 | 8 |
| 其中该学季显示横线 | 2 |
| 其中已撤课程 | 2 |

两处横线分别为 [半导体方向](https://www.seasoasa.ucla.edu/curric-24-25/83-chem-semi-cur-24.html) 的 CH ENGR C116（示例第 3 季，化工页列冬）和 [材料方向](https://www.seasoasa.ucla.edu/curric-24-25/89-matl-matl-cur-24.html) 的 MAT SCI 150（示例第 2 季，材料页列春）。横线本身无法证明课程已撤销。以上数字按出现位置统计，不代表 177 门独立课程或全校覆盖率。

## 学分与转学示例

各格单位数区间分别相加，9 表与印刷区间相等，4 表有交集但上下限不完全一致，1 表有无法判定的数字格式。重叠只说明区间有交集，未验证不同选项可同时成立。[生物工程表](https://www.seasoasa.ucla.edu/curric-24-25/78-bioeng-cur-24.html) 的两格分别为 “1 4” 与 “0 4”，保留原值。

另读入口所连的计算机科学与计算机科学及工程两个现行转学示例工作簿，合计关联到 10 个 UCLA 本科项目。每份保留第 1 示例的普通版、含暑期版及第 2 示例。转学后的学年与四年制新生分开。6 条示例路径的 52 个时期有 86 个具名课号。其共同前提包含完成物理和英语写作、数学除 61 外的部分，第 1 示例另含 CS 31、32 和全部通识，第 2 示例含 CS 31 及三门通识。EL ENGR 与 EC ENGR 保留校方原写法。转学示例未混入上方分母。

## 定位与复算

[data/coverage.json](data/coverage.json) 记来源与统计。[pages-01.jsonl](data/pages-01.jsonl) 的 at 为入口 a[href] 顺序，从 1 起。blocks 内 cells 存 [HTML 行号, 单位数字符串, 课号, 标记, 脚注编号]。拟开课 rows 存 [行号, 编号, 秋冬春标记]，计算机页行号用 et_pb_row 容器顺序，其他用 tr。未通过年份检查、跨列、空格、显式停开等分别记录。[comparison.jsonl](data/comparison.jsonl) 每行用 plan、posting 关联两个 at，提供原行号和比对结果。每个源页记录查阅日期和原始 SHA-256。

```sh
python -B -m university.catalogs.pathways.samueli.records
python -B -m unittest university.catalogs.pathways.samueli.test_samueli
```

离线验证仅需 Python 标准库。重新提取使用 lxml 和 openpyxl，以只读方式读取 Sheet1，禁用外链。保留原始材料在本地缓存。下列命令分别采集新批次和复算同批快照。

```sh
python -B -m university.catalogs.pathways.samueli.records --fetch --out tmp/catalogs/new-samueli
python -B -m university.catalogs.pathways.samueli.records --replay --out tmp/catalogs/check-samueli
```
