# Johns Hopkins · Fall 2026 教室压力研究

[登记文件](fixed.json)在求解前锁定两本科层次检索的 2,529 个键、校历与涉及的资源字段。只保留复建代码、摘要和校方链接。按[班表复建说明](../policies/HOPKINS.md)在本地取得公开查询记录，再用下列命令核对。发现改期或限额变动后应建立新版本，保留原试验。

~~~python
from university.homewood.observation import observed, cases
rows, coverage = observed("output/jhu")
print(coverage)
for design, rooms in cases():
    print(design)
~~~

- 732 个键有撤课、时间不明、容量争议或其他待核字段。另有 187 个 Peabody 键，不把其课程放到 Homewood 的教室。剩下 1,610 个 Homewood 键包含 919 个课号和 2,047 个组件时段，展开有 45,245 个日历场次。满额仅用于场地压力试验，无法得到上课人数。
- [注册处公共教学楼清单](https://studentaffairs.jhu.edu/registrar/general-pool-classrooms/)中的 15 个楼名与[技术教室目录](../policies/HOPKINS_ROOMS.md)按楼名匹配。两种口径均排除翻修信息未消除的 Shaffer 001。主口径名义 85 间、4,748 席。技术目录口径另含 Hackerman 和 Wyman Park，共 88 间、4,897 席。校方只列楼名，没有证实楼内每间是否归注册处管理。
- 按两种物理上课关系，分别考虑各班独立，或同一课号、同一讲课或研讨类型、同一整组日期和时刻的班别合在一处。后者保留所有列出的容量之和，讨论、实验和其余组件独立。缺少教务物理班号，两个条件均属假设。跨列课可能改变实际占用。
- 在两组场地中，分别对常态与逐栋停用做压力检查。共 68 项。时段仅按容量匹配，场地全空是乐观假设，按满额用房是压力假设。未核课程资格、教师、设备、教室的实际预留和本研共享，未给出真实缺房数。逐时段匹配也无法保证同一课程全学期使用同一间教室。

`WFLA_JHU_OBSERVATIONS` 设置为本地查询目录后，`python -m pytest -q university/homewood` 会增加原始数据复核。
