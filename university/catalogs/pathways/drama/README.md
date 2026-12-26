# USC 戏剧艺术学院的年级组和方向限制

[院系本科入口](https://dramaticarts.usc.edu/programs/undergraduate/)在 2026-12-26 链接 8 个 BA 或 BFA 页。地址含 `programs-archive`。这些页由当前本科入口指向，**未确认培养图适用的目录年度**。同一学院在 [USC 本科目录](https://www.usc.edu/majors-minors/)的 13 个 ID 均有院系规则或培养材料，7 个有年级组，6 个在同一示例的四个年级都能找到明确课号。目录将 BA 五个方向单独列项，不把五个方向算成五份新培养图。

## 分组依据

6 份 BFA 图分别来自[舞台与银幕表演](https://dramaticarts.usc.edu/programs-archive/bfa-in-acting-for-stage-and-screen/)、[音乐剧](https://dramaticarts.usc.edu/programs-archive/bfa-in-musical-theatre/)、[声音设计](https://dramaticarts.usc.edu/programs-archive/bfa-in-sound-design/)、[舞台管理](https://dramaticarts.usc.edu/programs-archive/bfa-in-stage-management/)、[技术指导](https://dramaticarts.usc.edu/programs-archive/bfa-in-technical-direction/)和[戏剧设计](https://dramaticarts.usc.edu/programs-archive/bfa-in-theatrical-design/)。[戏剧艺术 BA](https://dramaticarts.usc.edu/programs-archive/ba-in-dramatic-arts/)的第四年只列范围、类别等位置。6 份图注明须经课程委员会最终审核，技术指导页未见该提示，未据此判定其已获批准。

原页按年级分四块，每块两个非空段落，未标秋春。保留原 HTML 行号、段落索引及换行后的位置。56 组中有 49 组含至少两格明确课号。278 格里 161 格单课号、7 格明确任选、85 格类别、10 格范围、10 格斜线待核、2 格可选具名课或类别、2 格六学分多课号待核、1 格列表举例。保留 `Writing 150` 等原始前缀和 `aL`、`g` 等后缀，未推定和注册课号等价。

* 舞台管理大三和大四的第一组均出现 THTR 443/491，并提示隔年。未标明单、双年各开哪门，也未推定两门同修。
* 戏剧设计两格分别列多个用 or 连接的课号，总量为 6。未将其转成每门 6 学分或固定选两门。技术指导有 THTR 225g 和一处选修未标单位。各组的 `printed_numerals_sum` 只对标出的单位数取和，包括可选项和对部分分支有效的值。不能作为实修学分或毕业下限。
* BA 页允许大一第二学期起加方向。只有音乐剧方向明确列出 2026 秋起须试演。[视觉与表演艺术研究 BA](https://dramaticarts.usc.edu/programs-archive/ba-in-visual-performing-arts/)涉及七个学院，页面写明仅面向在读 USC 学生、128 单位及外语要求。合作方标签保留在该学位下，未新增目录 ID。
* 其余 7 页给出通识、写作及全球视野课程数，全球视野可与通识重计。不能把这些数简单相加。[来源清单](data/sources.json)按页保留条件所在行、摘要和目录指针，未验证指针所指的完整目录。未获取上课日期、真实共选率、班级限制和开设频率。

## 读取与复算

```python
from university.catalogs.pathways.drama import records

for block in records.group_options(3):
    print(block["name"], block["group"], block["named_slots"])
for program in records.programs():
    print(program["name"], program["parent_id"], program["facts"])
```

```sh
python -B -m university.catalogs.pathways.drama.records
python -B -m unittest university.catalogs.pathways.drama.test_drama
python -B -m university.catalogs.pathways.drama.source --fetch tmp/catalogs/drama-next
python -B -m university.catalogs.pathways.drama.records --raw tmp/catalogs/drama-next --out tmp/catalogs/drama-next-release --reviewed YYYY-MM-DD
```

离线复核只需标准库。后两条用 lxml 读取公开 HTML 并提取，替换日期为实际复核日。需新目录，缓存仅本地使用。上游网站可能调整布局或内容，应另核对后再发布新版本。
