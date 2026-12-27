# Reproduce the fixed-resource experiments

These methods test synthetic enrollment and emergency scheduling. The published university program examples use conditional public simulations. Every formal `pass_95` is null. Keep real institutional acceptance separate.

Run the commands below from the repository root with the project dependencies installed. Full cold reconstructions at 50,000 people can take many minutes. Allow only one benchmark process at a time. Each measured case launches a separate single-worker process. Timing and memory depend on the host. Historical verification checks the original observed measurements for internal consistency and independently replays the schedules. It does not reproduce elapsed seconds.

## Select a check

| Need | Command |
| --- | --- |
| Observe a fast exact counterexample and its release fallback | `python -m pytest -q university/coordination/test_fresh.py` |
| Check recovery integrity and the 20-second boundary | `python -m pytest -q university/coordination/test_online.py` |
| Test the isolated validation index against hostile changes | `python -m pytest -q university/coordination/test_readonly.py` |
| Check a protected comfort floor, a four-room rotation and alternative timetables | `python -m pytest -q university/coordination/test_welfare.py` |
| Reconcile overlapping groups, partial enrollments, and unsolved cases | [Attribution commands](ATTRIBUTION.md) |
| Replay the original 102 physical observations | [Placement commands](README.md#multiple-physical-appointments-for-one-course) |

## Check the recorded timetables

Each command uses the archive named in its corresponding experiment. Method-only freezes precede result releases. A missing archive means that experiment cannot yet be replayed from that revision.

```sh
python -m university.coordination.online_report verify
python -m university.coordination.online_study verify
python -m university.coordination.fresh_study verify
python -m university.coordination.readonly_study verify
python -m university.coordination.welfare_study verify
```

* **Online** reconstructs eight disclosed emergencies using both full rebuilding and a pre-indexed roster. The clock includes generation of a full plan and impact report and the first independent audit. Input generation, event-independent preparation and a subsequent complete cold reconstruction are reported separately. Each event's affected and total counts have separate thresholds.
* **Fresh** accepts only the campus document. The candidate teaching map contains no student assignment. The new solver first tests whether complete enrollment at those positions attains the resource bounds. If that fails, it releases the tentative positions while retaining every actual lock. A template conflict does not imply campus infeasibility.
* **Read-only validation** compares eight indexed repairs with both historical controls. The initial validation reuses large immutable key sets during one call. Every source and complete input is hashed at entry and exit. The original independent audit must match each delivered candidate in all fields before any on-time credit is given. An unequal or missing result has zero on-time credit.
* **Welfare** holds each original enrollment, instructor duty and section capacity constant while exploring eligible clocks. The default protects individuals. Three weighted sensitivity cases may cause real tradeoffs within this synthetic exercise. A separate simultaneous room-cycle diagnostic tests occupancy coupling. Check each role's peak, early meetings, adjacent pairs, travel, long gaps and harmed-person counts. Unknown preparation, grading and homework durations remain unmeasured.

## Generate new archives separately

Use unused destinations. Existing checkpoints are read and checked on resume. Historical release files are never replaced. Each new archive can be verified without relying on the measured time matching the original. The commands use the published placement controls by default. To compare against your own [placement reproduction](README.md#multiple-physical-appointments-for-one-course), pass its archive as `--previous` to both the fresh run and its verify step.

### Events

#### Historical timing conditions

The 16 original online trials ran sequentially on a shared Windows host. The measurements cover one attempt per method and incident. Other programs ran on the same machine. They may affect the observed wall times, and these observations do not support a general speed claim. Neither the recorded results nor any trial selections were changed in response to background load.

The following UTC times on 27 December 2026 are approximate. For each online endpoint, add the recorded generation, preparation, incident construction and delivery durations to `started_utc`. The separate cold-check interval also has a short intervening step for preparing the lossless replay input. The archive retains the raw durations.

| Record | Estimated end of online delivery | Observed background activity |
| --- | --- | --- |
| 50,000 people, first withdrawal, full rebuild | 11:31:21 | A separate Python process was observed from about 11:31:10. Roughly eleven seconds may overlap the online interval. Its purpose was unconfirmed. |
| 50,000 people, two withdrawals, full rebuild | 12:00:19 | A separate aggregate review reported two single-worker windows of 12:02:10–12:02:25 (3.3 and 8.8 seconds of computation) and 12:04:32–12:04:57 (4.9 and 13.3 seconds). Both fall after estimated delivery and within the subsequent cold replay of approximately 396 seconds. |

Both full-rebuild deliveries missed the 20-second limit. The deadline counts remain unchanged. The original fixed-seed measurements are retained without retries or subtraction of background time.

```sh
python -m university.coordination.online_study run --out tmp/dec27/coordination/new-online
python -m university.coordination.online_study export --out tmp/dec27/coordination/new-online --archive tmp/dec27/coordination/new-online.json
python -m university.coordination.online_report export --archive tmp/dec27/coordination/new-online.json --table tmp/dec27/coordination/new-online.md
python -m university.coordination.online_report verify --archive tmp/dec27/coordination/new-online.json --table tmp/dec27/coordination/new-online.md
python -m university.coordination.online_study verify --archive tmp/dec27/coordination/new-online.json
```

### Fresh enrollment

```sh
python -m university.coordination.fresh_study run --out tmp/dec27/coordination/new-fresh
python -m university.coordination.fresh_study export --out tmp/dec27/coordination/new-fresh --archive tmp/dec27/coordination/new-fresh.json --table tmp/dec27/coordination/new-fresh.md
python -m university.coordination.fresh_study verify --archive tmp/dec27/coordination/new-fresh.json --table tmp/dec27/coordination/new-fresh.md
```

### Isolated validation index

```sh
python -m university.coordination.readonly_study run --out tmp/dec27/coordination/new-validation --previous tmp/dec27/coordination/new-online.json
python -m university.coordination.readonly_study export --out tmp/dec27/coordination/new-validation --archive tmp/dec27/coordination/new-validation.json --table tmp/dec27/coordination/new-validation.md
python -m university.coordination.readonly_study verify --archive tmp/dec27/coordination/new-validation.json --table tmp/dec27/coordination/new-validation.md --previous tmp/dec27/coordination/new-online.json
```

### Fixed rosters and comfort

```sh
python -m university.coordination.welfare_study run --out tmp/dec27/coordination/new-welfare --previous tmp/dec27/coordination/new-fresh.json
python -m university.coordination.welfare_study export --out tmp/dec27/coordination/new-welfare --archive tmp/dec27/coordination/new-welfare.json --table tmp/dec27/coordination/new-welfare.md
python -m university.coordination.welfare_study verify --archive tmp/dec27/coordination/new-welfare.json --table tmp/dec27/coordination/new-welfare.md --previous tmp/dec27/coordination/new-fresh.json
```

## Inspect an individual synthetic daily profile

A compressed profile holds the whole dated schedule measurement for each member, plus term values and counts. The index uses the sorted, fixed identity list. Reconstructing the map checks membership, content hashes, profile bounds and the exact number of people.

```python
from university.coordination import placement_cases, welfare_audit, welfare_study
from university.coordination.study import read

study = read(welfare_study.ARCHIVE)
case = study["results"][0]
doc, published = placement_cases.system(case["N"])
row = case["variants"]["protected"]["result"]
if row is None:
    raise RuntimeError("No verified protected timetable in this record")
ids = sorted(published["assignments"])
profiles = welfare_audit.restore_profiles(row["people"]["student"]["profiles"], ids)
person = profiles[ids[0]]
print(person["peak"], person["adjacent_high"], person["daily"])
```

For teaching staff, use the instructor profile and all IDs in `doc["teachers"]`, including any inactive standby staff. A protected full roster does not establish simultaneous improvement for both roles. The separate paired comfort flag requires a strict P95 peak decrease on both sides.
