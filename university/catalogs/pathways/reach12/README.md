# 第十二版课程要求和培养样例覆盖

截至 2026-12-26，沿用 [reach11](../reach11/) 的 41 所学校、4332 个本科招生目录 ID。新增 [USC 媒体](../usc_media/)、[USC Price](../usc_price/) 和 [Michigan SMTD](../smtd/) 三个模块。原始校方网址、核对日期、年份和课程表可用范围见相应模块。旧课表、现行指导表、未标届别的跨院要求均保留原范围。

|按目录 ID 去重|可追溯要求|具名课程|样例|样例带年级课号|同一份表四年各有课号|
|---|---:|---:|---:|---:|---:|
|上一版|4165|2966|1378|1032|586|
|USC media 增量|5|5|5|4|3|
|USC Price 增量|3|3|0|0|0|
|Michigan SMTD 增量|17|17|15|15|13|
|本版|4190|2991|1398|1051|602|

- 仍有 142 个 ID 在当前范围内没有链接，2792 个有链接但没有样例。全体 4332 个里有 2934 个未获样例证据。后四项各核查过 35 校，其他学校缺证不能据此判定校方没有公开资料。
- USC 169 个有链接，38 个待补。Michigan 107 个有链接，21 个待补。其余学校整行不变。目录统计包含同一跨院项目在两个院系各自列出的 ID，不能换算成互斥学位、招生名额或学生数。
- 只有目标、学分或先修等要求而缺样表时不补排课程。学期表属于校方指导，不能证明当前实际修读、开放班级、冲突可行性及毕业审计通过。

### 离线复核及工作簿输入

```text
python -m university.catalogs.pathways.reach12.coverage --deep
python -m university.catalogs.pathways.reach12.coverage --school umich.edu --title Interarts
python -m university.catalogs.pathways.reach12.coverage --school usc.edu --metric sample
python -m university.catalogs.pathways.reach12.coverage --out tmp/catalogs/reach12-replay.json
python -m unittest university.catalogs.pathways.reach12.test_reach12
```

`--out` 需要不存在的新文件。工作簿替换原覆盖模块导入即可取得相同的累计接口。若同时展示增量，可按 ID 与来源集合做差。

```python
from university.catalogs.pathways.reach12 import coverage as reach

for item in reach.prior.reach.schools():
    row, support = reach.school_rows(item)
    if item.school in {"usc.edu", "umich.edu"}:
        _, prior = reach.baseline.school_rows(item)
        for metric in reach.METRICS:
            delta = sorted(support[metric].keys() - prior[metric].keys())
            print(item.school, metric, len(delta))
```

`reach.progress_rows()` 提供全体 41 校的累计行。三项来源的 `records.progress_rows()` 是各自的单独证据。以 `program_id` 统计去重，不能把工作簿的不同样例和多份版本行相加。
