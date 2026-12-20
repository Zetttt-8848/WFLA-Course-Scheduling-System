# Boston University 专业页补充核查

[BU 本科目录](../../programs/bu.edu.jsonl) 的 202 条主记录在合并相同网页和去除片段后对应 194 个不同公开页面。2026 年 12 月 20 日全部完成查阅。页面和项目映射见 [独立数据目录](../data/bu.edu/coverage.json)，原格式与位置规则沿用 [原生项目核查](../README.md)。

170 页出现形似课号的标记，对应 175 个项目编号。在内容区选取的 5,533 个段落或列表项中，记录 7,543 次课号提及、1,107 行带有数量与单位、197 行带先修关键词、126 行带学年词。数量可能是课程所属组的要求或例外条件。保留含学院前缀和省略前缀的原有标号，不推断两种写法能直接替代。

没有从段落词推断逐年排课。部分页面含本硕贯通、荣誉、免修或旧政策说明，例如 [计算机本硕项目](https://www.bu.edu/academics/cas/programs/computer-science/ba-ms/)。未统一确认适用年版。本层的 existing_unit_links_by_entry 统计含任意目录关联的 200 项，包括一条仅有分组标签的记录。在 [41 校原始清单](../../coverage.json) 采用的具名单位口径下为 199 项，没有新增单位归属。

```sh
python -B -m university.catalogs.pathways.records --school bu.edu
python -B -m unittest university.catalogs.pathways.bu.test_bu
```

重新采集需 lxml，工具按站点的爬取间隔限速。缓存默认只保留在 tmp/catalogs/pathways。持有原始同批缓存时使用第二条命令重放。

```sh
python -B -m university.catalogs.pathways.records --school bu.edu --fetch --out tmp/catalogs/new-bu
python -B -m university.catalogs.pathways.records --school bu.edu --replay --out tmp/catalogs/check-bu
```
