# 逐校场地与容量核查

[公开课表](PUBLIC.md) 与场地清单共用域名和房间键。2026-12-20 快照在 41 所学校共保留 2,169 条场地线索，包含 2,151 个明确的标称容量值。各校材料的范围与时间相差很大，有的覆盖整份通用教室表，有的只覆盖院系、某栋楼或一间教室。部分是会议室、历史装修案例或多功能场地。**没有一所学校的公开材料能据此确定每个教学时段的可用教室、可招生人数和已占座位。**

## 使用

~~~sh
python -m university.policies.facilities --xlsx output/room-evidence.xlsx
python -m pytest university/policies -q
~~~

~~~python
from university.policies.offerings import rooms
from university.policies.facilities import inventory

print(inventory("wisc.edu"))
for room in rooms("wisc.edu"):
    if room["service"] == "Offline":
        print(room["room_id"], room["capacity"], room["source"])
~~~

程序按 index.json 的字段顺序和分片校验和还原事实。房间编号作为字符串，保留前导零。按学校域名、楼名与房间标识定位。不同目录中带前缀的显示名没有强行转换成统一的校内编码。没有机构确认的跨表对照时不要模糊合并。

## 如何判断能否用来排课

1. 先看 source、edition 和 capacity_basis。输出的 term 表示研究对象为 2026 秋，场地材料本身可能是旧表或未标年。不要给未标年的设施补写 2026 秋的有效期。
2. 查看 service。只有[威斯康星大学麦迪逊分校秋季通用教室清单](https://registrar.wisc.edu/fall-classroom-list/) 的本版来源明确列出 Fall 2026 服务状态。排除重复表头后共 361 间，其中 356 间列为在用，5 间列为停用。即使列为在用，也要查具体日期、时间、维修、预留及其他教学活动。其他学校缺服务状态时，停用数保留空白。
3. 查空间用途、限制、设备及无障碍条件。features 仅保留可见的部分特征，未列出某种设备时不能认定设备不存在。教学、活动和考试布置所容纳的人数可能不同。
4. 最后另核班次容量、院系保留、同课异号共享席位、人员和授课资格。使用标称座位数进行情景计算时，必须披露其作为假设上限的依据，不能当作已核招生名额。

## 重要来源与缺口

- [UCLA 通用教室清单](https://registrar.ucla.edu/faculty-staff/classrooms-and-scheduling/general-assignment-classroom-inventory) 提取 190 条，与页面公布的该类教室数量相同。[Northwestern](https://www.registrar.northwestern.edu/room-request/classroom-directory.html) 提取 118 条。[Illinois](https://www.registrar.illinois.edu/faculty-staff/course-catalog-and-scheduling/classroom-capacities/) 提取 309 条。这些目录未囊括所有院系空间。
- [Emory 统筹教室](https://registrar.emory.edu/faculty-staff/classroom-scheduling/room-photos.html) 和[院系教室](https://registrar.emory.edu/faculty-staff/classroom-scheduling/department-room-photos.html) 分别提取 88 条和 50 条。前者与 [2026 年 7 月政策](https://registrar.emory.edu/_includes/documents/sections/faculty-staff/classroomschedulingpolicy.pdf) 所称 86 间及分档合计 82 间不一致。保留原表各行，不选择其中一个数字当作实际可用量。
- [UCSD 的设施表](https://facilities.ucsd.edu/NA/ClassroomAttributes/Default.htm?view=ClassroomAttributes) 仅纳入能够同时核对楼名、房号、容量和注册处标记的 139 行。[佛罗里达大学](https://it.ufl.edu/classrooms/browse-classrooms/) 的 196 个目录项目中单独排除 4 个标明 Jacksonville 的地点，保留 192 个带逐室证据的项目。是否属于同一通勤区仍需实测。
- [CMU Pittsburgh 教学空间表](https://www.cmu.edu/es/docs/classrooms.pdf) 标 S26，2025-11-05 修订。按页和列读取 542 个房间行，表尾总数标作 536。CA 的 108 和 115 各出现两次，按楼码房号保留 540 个键。5 行原值为 0，未确认用途，容量留空。Tepper 1308 在该表为 62，另一个[校方教学中心来源](https://www.cmu.edu/teaching/TELclassrooms/) 为 64，暂不选定。此校记录也含办公室、实验室和工作室，不能直接用作秋季通用授课容量。
- [MIT 翻新项目](https://registrar.mit.edu/classrooms/classroom-renovation-planning/recent-projects) 与[计算学院教室资料](https://computing.mit.edu/about/mit-stephen-a-schwarzman-college-of-computing-building/first-floor-classroom/) 可确认部分房间或设备，不能据此推定其余课表地点。斯坦福 CoDa 容量含助教位置，UC Irvine 部分开放无障碍位置另列，计数口径不同。
- [哥伦比亚大学](https://registrar.columbia.edu/content/pupin-laboratories-information-and-photos)、[乔治城大学](https://spaces.georgetown.edu/profiles/icc-auditorium-2/) 等仅为单室例子。达特茅斯、约翰斯·霍普金斯、宾大、NYU 等存在旧资料，务必查看版本列。

除 Illinois 与 Caltech 的公开课表重建器外，其他学校以随库的版本化事实清单为复算输入。逐室记录的来源链接支持回查。重新采集网页属于一次新观测，不能假定结果与该快照相同。
