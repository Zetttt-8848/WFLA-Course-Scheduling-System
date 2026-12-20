# 本科项目、学术单元与培养路径的增量核查

在 [既有目录](../README.md) 之外保留各校本身的培养结构。原有 program_id 和 unit_id 不改写。本层用网页证据区分同一项目、同一系的背景资料、名称需要复核的历史项目，以及尚未匹配的情况。

## 原生培养表与学科页面

2026-12-20 核查的这一批中，Caltech 与 Dartmouth 页面有 2026–27 版标识。UC San Diego 实时课程体系页未明确标出适用学年，保留空值。均无个人数据和实际选课需求。

| 学校 | 本科目录条目 | 有相关页面 | 证据与缺口 |
| --- | ---: | ---: | --- |
| [Caltech](https://catalog.caltech.edu/current/information-for-undergraduate-students/graduation-requirements-all-options/) | 26 | 26 | 与学校公布的 26 个 options 数量相符。21 个项目有 31 张学年表，另有 2 张全校第一学年示例。25 项找到 division 关联，个性化 ISP 保持未分配。 |
| [Dartmouth](https://dartmouth.smartcatalogiq.com/en/current/orc/departments-programs-undergraduate/) | 53 | 53 | 对接 38 个本科组织目录页和 Neuroscience 主修子页。49 项有关联的部门背景。French、Italian、Russian、Russian Area Studies 4 项只给出待复核的相关系，不宣称同名主修仍可申请。 |
| [UC San Diego](https://catalog.ucsd.edu/front/courses.html) | 165 | 164 | 读取 88 个 undergraduate program 链接和补充的 [BDAAS](https://catalog.ucsd.edu/curric/BDAAS.html)。College Special Individual Majors 不套用普通专业要求。 |

### 证据的适用范围

- [Caltech 第一学年表](https://catalog.caltech.edu/current/information-for-undergraduate-students/graduation-requirements-all-options/typical-first-year-course-schedule-all-options/)作为共同背景单独保留。按项目内表格保留不同方向、project 和 thesis 选择及暑期节点，合并前必须复查脚注。每行按原表列顺序记录 [行号，课程号线索，标志，第一至第三学段的数值文本]。短横线、空格、or、and/or、上限和区间保持区别。组合课号、学段字母、跨列课与未具名的 electives 不拆作独立需求。
- 按列仅在小计和每个参与项均为数字时核对。短横线跳过，缺项或条件项转为不可核对。303 个列检查中，271 个直接相等，23 个不能核算，9 个直接加总有差异。例如 [Computer Science](https://catalog.caltech.edu/current/information-for-undergraduate-students/graduation-requirements-all-options/computer-science-option-and-minor-cs/) 第二年部分学段的数字合计与表末值不符。保留原数和差异标志，需结合脚注与替代选项复核。
- Caltech 关联的主要证据为 [Admissions 单项页](https://www.admissions.caltech.edu/why-caltech/academics/majors-minors) 上的 Division 链接、[EAS 的本科 options 段落](https://www.eas.caltech.edu/academics/undergraduate-education) 和 [GPS 的 ESE 本科要求](https://www.gps.caltech.edu/academics/undergraduate-program/undergraduate-program-requirements/undergraduate-requirements-ese-major)。同一单元可能出现多条来源。该信息不能单独证明唯一主管部门、跨院师资归属或教师容量。
- Dartmouth 所用 ORC 由[校方注册办公室](https://registrar.dartmouth.edu/faculty-administrators/course-management/orccatalog-editing-reviewing)指向 SmartCatalog。组织页标题匹配校方单位，不同拼写及跨学科名称的对照在 records.py 中可查。African and African American Studies 与 Neuroscience 使用 ORC 专属标识。新关系是目录主题关联，未把所有课程、辅修或荣誉项目并入同一专业。
- UC San Diego 通过既有学科分组和项目名称对接官方课程体系页，相关系页面可能同时包含多专业、本研共用、辅修及历史要求。语境匹配没有给单个学生判定课程资格。

### 存储与复现

各校的 `data/<school_id>/links.jsonl` 储存项目对照。原单位列表为 `catalog_unit_ids`，新增关系 `new_units` 逐条记录来源。页面数据按 480,000 字节以内分片，`coverage.json` 列出范围、分母与规范化指纹。网页指纹为原始 HTML 的 SHA-256，本地缓存以 gzip 压缩，不提交网页原文。

`observations` 依次为 [容器序号，段落或列表项序号，课程号，语境标签，数量提示，最低成绩词，GPA 词，学年词，数量与单位]。具体容器见 native.py 的 observations，序号从 1 起。Dartmouth 只取显式课程链接，Caltech 和 UCSD 只保留形如学科号加数字的文本线索。不能从编号推断年级。语境词可能出现在例外、不适用或建议段落中，不能直接转成排课硬约束。

```sh
python -m university.catalogs.pathways.records
python -m unittest university.catalogs.pathways.test_records
python -m university.catalogs.pathways.records --fetch --school caltech.edu
python -m university.catalogs.pathways.records --replay --out tmp/catalogs/pathways-check --school caltech.edu
```

前两条使用标准库离线复核。后两条示例需要 lxml 5.3 或兼容版本，其他学校可替换为相应域名。抓取遵守各主机的公开访问限制和等待间隔，默认缓存路径 tmp/catalogs/pathways。历史网页变化时重放将报告差异。来源更新需在新的空目录执行 `--out` 并复核后单独发布。
