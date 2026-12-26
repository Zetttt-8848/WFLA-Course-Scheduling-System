# Boston University · 2026 秋计算机课表与名义室容

从 [CAS CS 13 门课程的公开班表](BOSTON.md)中取 86 条常规记录。考试预留未计入。按楼名缩写和房号与[校方教室目录](https://www.bu.edu/classrooms/find-a-classroom/)核对，保留前导零及字母。网页未注明室容生效学期，容量以 room capacity 为单位。每间房的来源、检查日、查询方法、教室标签和白名单设备见 [bu-spaces.json](bu-spaces.json)。教室标签和设备仅记录明确出现的条目，未列出不能推出没有。

| 核对范围 | 结果 |
|---|---|
| 42 个不同房号 | 37 间直接核对，4 间从公开索引核对，CDS 701 未匹配 |
| 86 条课表记录 | 82 条匹配，3 条为 CDS 701，1 条教室备注冲突 |
| 课程表内同室同日钟点交叠 | 0 对。仅检查本批 13 门课的常规周时刻 |
| 最常出现的房号 | [CDS 364](https://www.bu.edu/classrooms/classroom/cds-364/) 有 5 门课的 28 条记录，名义 35 座，带 Proprietary 标签，需查使用许可 |

- 2026-12-20 和 12-26 核对直接页面，要求标题、Building Code、Room Number 同时匹配，并读到 Capacity。CDS 701 的候选目录页返回 404，仅说明这一路径未取得资料。已有 [CAS 426](https://www.bu.edu/classrooms/classroom/cas-426/) 48 座与本版一致。未将两版房间相加。
- 12 月 26 日有 4 间的连接错误，另取官方页面公开检索索引。[CGS 129](https://www.bu.edu/classrooms/classroom/cgs-129/) 605 座，索引标记 4 天前。[MCS B33](https://www.bu.edu/classrooms/classroom/mcs-b33/) 35 座和 [STO B50](https://www.bu.edu/classrooms/classroom/sto-b50/) 220 座，均标记 2 个月前。[PSY B53](https://www.bu.edu/classrooms/classroom/psy-b53/) 44 座，标记 3 个月前。标签描述检索快照，无法反推网页更新时间。
- [CS 506](https://www.bu.edu/academics/cas/courses/cas-cs-506/) A9 的 CAS 233 与教室备注里的 SOC B63 不同，备注日期为 2025-09-18。保留 [CAS 233](https://www.bu.edu/classrooms/classroom/cas-233/) 的 42 座资料，但本条 `nominal_room_limit` 留空。所有教学班的 `section_max`、`seat_available` 和 `verified_room` 保留未知。

## 局部停用筛查

假设 CDS 364 停用，以 CAS CS 111 B7 原时刻和 35 人、HDMI、Windows 电脑、Zoom 设备为筛选条件。35 人和设备需求为演示设定。其他 41 个不同房号中有 22 个通过名义容量、已列设备和本批已知占用三项筛查。CAS 213 和 CAS 522 有时间交叠。筛查未使用整校占用、设备实时状态、出入权限、可达性或实际班额，不能将 22 间当作可调配资源。

```python
from university.policies import boston_spaces as b
matches = [r for r in b.meetings() if r["nominal_room_limit"] is not None]
options = list(b.screen("CAS CS 111", "B7", places=35,
                        features=("HDMI","Computer-Windows","Zoom Capable")))
```

```text
python -m university.policies.boston_spaces
python -m pytest university/policies/test_boston_spaces.py -q
```

联网复核前须确认访问规则，另备 requests、beautifulsoup4，使用新目录。`python -m university.policies.boston_spaces_source tmp/policies/bu-review` 仅逐间读取公开教室页，最短间隔 15 秒，未公开或连接失败时保留空缺。`--pack 新文件.json` 只打包本地核对结果，缺文件即停止。可按上述目录原页逐个复核后更新独立版本。本批 4 条 indexed_directory 由人工核查索引，直接重采时页面可能已变动。
