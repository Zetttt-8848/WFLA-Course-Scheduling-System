# 本科项目与学术单位目录

**2026 年 12 月 19 至 20 日公开网页快照**，格式版本为 `ug-directory-1`。41 所大学共记录 4,332 条主修或学位路径，另列 2,913 条相关条目。主记录中 4,104 条至少有一个来源可追踪的单位或学科标签。未匹配的 228 条保留。不同学校列的是不同粒度的项目，以上数字仅用于检查采集结果。

[逐校覆盖表](coverage.json) 列出学校、学年、分母、适用范围、项目数、未覆盖项和证据入口。[逐校目录](programs/) 可按学校域名读取，例如 [MIT](programs/mit.edu.jsonl)、[Dartmouth](programs/dartmouth.edu.jsonl) 和 [UC San Diego](programs/ucsd.edu.jsonl)。[来源清单](sources.json) 的 325 个校方网址中，306 个使用公开 HTML，1 个使用公开站点地图，18 个使用校方网页的公开索引。合并字段和收录规则见 [registry.json](registry.json) 和 [extract.py](extract.py)。

## 分母如何读

8 校找到可以定位的明确数值。只有 Harvard 和 Caltech 的公布口径与这里的主项目计数直接可比。另 33 校的 `official_total` 留空。逐条枚举、图表行数、网页搜索结果、学校公布的学位总数有各自的含义。

| 校方证据 | 校方数值 | 主记录 | 口径核对 |
|---|---:|---:|---|
| [MIT Facts](https://facts.mit.edu/degrees-majors/) | 56 | 55 | [Degree Charts](https://catalog.mit.edu/degree-charts/) 58 条命名图，按相同项目链接合并跨院重复后 56 条，另列仅第二专业的 STS。 |
| [Princeton Admission](https://admission.princeton.edu/academics) | 37 | 38 | A.B. 与 B.S.E. 各列 Computer Science，项目名去重得到 37。 |
| [Harvard Concentrations](https://college.harvard.edu/academics/liberal-arts-sciences/concentrations) | 50 | 50 | 未筛选卡片数。双学位选项留在同一卡中。 |
| [Caltech Academics](https://thisis.caltech.edu/academics) | 26 | 26 | [Graduation Requirements](https://catalog.caltech.edu/current/information-for-undergraduate-students/graduation-requirements-all-options/) 的 Option 代码。 |
| [Duke Admissions](https://admissions.duke.edu/academic-possibilities/) | 69 | 56 | 主修卡片可同时列 BA 与 BS，保留跨系主修选项。 |
| [UChicago College](https://college.uchicago.edu/academics/programs-study) | 69 | 58 | [List of Majors](http://collegecatalog.uchicago.edu/thecollege/programsofstudy/) 的链接行数，差异未消除。 |
| [Carnegie Mellon Program Finder](https://www.cmu.edu/admission/majors-programs/undergraduate-program-finder) | 156 | 75 | 另有 55 个 Minor 和 26 个 Concentration，三类合计 156。 |
| [UCLA Registrar](https://registrar.ucla.edu/faculty-staff/courses-and-programs/major-and-minor-codes/undergraduate-majors-and-premajors) | 141 | 143 | 原表 182 行，另列 13 个标注停办学期的代码、26 个有效预专业代码。143 个有效主修代码对应 142 个名称。 |

逐校 `verified_programs` 表示已在所列校方目录观察到的主记录。它包含主修、独立学位路径、以 concentration 命名的主修、附具体学位的方向和联合项目。名称、代码、招生届别或学位可使同一领域出现多条。学校有时把历史项目留在网页中。仅凭目录不能认定可申请、当学期开课或覆盖全校。

`modeled_programs` 与 `tested_programs` 保留 null。要填这两列，需先完成独立的培养要求建模和指定学期评测，并逐项目回连证据。任何项目或单位数都不能充当选课学生数。禁止按条目比例分派学生、师资或课时。

## 字段与关联

- `school_id` 使用 41 所学校的固定域名。第一层按校分文件，每行一个 JSON 对象。项目与学术单位分别使用 `program_id` 和 `unit_id`。哈希输入含学校、授予路径、种类、公开代码、校区和消歧信息。排序变化不影响标识。版本更名或链接变化后需再次核对，哈希不是校方主键。
- `kind` 中 major、degree、degree_track、concentration、joint 为主记录。minor、certificate、track、secondary、premajor、undeclared、inactive、unresolved、outside、special 为上下文。相同卡片提供多个选项时保留卡片主类型。上下文数量只用于解释所解析的范围，不能称为完整辅修目录。
- `url` 是条目链接或目录页，可能含校方原有过期链接。核验时按 `source_id` 回查来源清单中的 **目录页**，再查 `locator` 和 `fields`。同项跨目录重复时 `also` 记录其他观察。每个来源有版本或学年、访问日期、标题、方法、哈希、状态和提取函数。未声明统一适用学年或校区时保留 null，网页访问日期不替代入学届别。
- `unit_ids` 可有多个，连到 [units.jsonl](units.jsonl)。school、division、department、subject 收录明确的学院、分区、院系或学术项目标签。section 和 code 只是目录路径或代码，单独出现时不算有具名关联。`parent_id` 仅表示目录层次。`multiple_unit_links` 包含同时链接学院和系的情况，不能当作跨院联合项目数。
- 有的学校直接在主记录列出单位，有的需要二次核对。Penn、UNC 通过项目链接匹配，Yale 通过学科链接匹配，Brown 和 Duke Trinity 按规范化名称与独立项目卡或主修栏匹配，Virginia 按学院网站域名匹配。所属目录或咨询单位并不能证明师资、教室或审批权限。Caltech 与 Dartmouth 只列单位，未确认逐专业对应关系。校方以人名命名的学院或项目保留其机构名称，未收集师生身份数据。
- 目录中 1,041 个具名单位或学科标签可相互嵌套，共同使用师资。源页面缺少明确指向时关联列表为空。`observations` 统计每页送入合并步骤的条目次数，单位清单与计数来源可为零。只对同一学校同一版本的明示相同记录合并，保留校方原有拼写差异、专业名称、双学位与旧届限制。

## 离线复核和采集

在项目根目录用 Python 3.11 或更新版本运行。复核已发布数据只需标准库。

```powershell
python -m university.catalogs.verify
python -m unittest university.catalogs.test_catalogs
```

校验会核对每个学校文件、域名、来源、跨表关联、条目去重、分类、公开总数、覆盖表和 [校验和](checksums.json)。首版以 Python 3.13、beautifulsoup4 4.12.3、lxml 5.3.0 解析。后两个包用于采集和 HTML 单元测试，可在独立环境安装。

```powershell
python -m pip install beautifulsoup4 lxml
python -m university.catalogs.harvest --fetch --cache tmp/catalogs/fresh --out tmp/catalogs/candidate
python -m university.catalogs.harvest --replay --cache tmp/catalogs/cache --out tmp/catalogs/replayed
```

`--fetch` 读取已复核的网址清单，已有缓存的页面不会重下。新一轮核验应选空目录。网络变化、拒绝访问、目录改版或统计口径改变可能导致中止。`--replay` 仅供持有原始缓存时逐页比对哈希并重新提取。仓库只发布结构化事实、来源和代码，不分发原始网页。全新检出后可直接做离线复核，不能要求已变化的网页逐字节重现旧快照。

[公开索引事实](indexed.json) 是访问受限或依赖动态呈现的校方网页中的短项目标签，逐页记录日期和原始网址。它们通过显式复核更新，`--fetch` 不会自动覆盖。其哈希覆盖规范化标签数组，其余来源哈希覆盖网页原字节。对新快照需人工复查学年、学校边界、分页尾页、站点地图、交叉项目、历史版本、分母和缺口。发现目录结构变化时更新解析规则和测试，在新目录生成候选，确认后再更新版本和校验和。
