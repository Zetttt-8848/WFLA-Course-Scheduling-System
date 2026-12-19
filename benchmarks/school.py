"""Run the complete paired same-day intervention sweep on school_demo(22)."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from repair import solve
from wfla.repair_adapter import audit_replay, build_problem
from wfla.repair_demo import fixture

LABELS = ("retimed", "changed", "student_periods", "distance")
SUCCESS = {"OPTIMAL", "FEASIBLE"}


def setup():
    global data, result, baseline
    data, result = fixture()
    baseline = build_problem(data, result, [])


def paired(case):
    index, kind = case
    lesson = result['lessons'][index]
    e = baseline['events'][index]
    assert e['id'] == lesson['id']
    resource = 'room:' + e['room'] if kind == 'room' else next(
        name for name in e['resources'] if name.startswith('teacher:'))
    problem = dict(baseline, outages=[dict(slot=e['start'], resource=resource)])
    def run(direct):
        report = solve(problem, seconds=5, direct=direct)
        if report['status'] not in SUCCESS:
            return [report['status']]
        issues = audit_replay(data, result, problem, report, direct=direct)
        if issues:
            raise RuntimeError((case, issues))
        moves = [[c['id'], c['start'], c['room']] for c in report['changes']]
        return [report['status'], *(report['metrics'][k] for k in LABELS), moves]
    one, many = run(True), run(False)
    if one[0] in SUCCESS and (many[0] == 'INFEASIBLE' or
                              (many[0]=='OPTIMAL' and many[1:5] > one[1:5])):
        raise RuntimeError(('scope contradiction', case, one, many))
    return [e['id'], kind, one, many]


def summarize(rows):
    summary = {}
    for kind in ('room','teacher','all'):
        pairs = [(a, b) for _, k, a, b in rows if k == kind or kind == 'all']
        ok = [b for _, b in pairs if b[0] in SUCCESS]
        summary[kind] = dict(
            pairs=len(pairs), direct=dict(Counter(a[0] for a,b in pairs)),
            linked=dict(Counter(b[0] for a,b in pairs)),
            additional=sum(a[0]=='INFEASIBLE' and b[0] in SUCCESS for a,b in pairs),
            changed_histogram=dict(sorted(Counter(b[2] for b in ok).items())),
            total_metrics={label:sum(b[i] for b in ok) for i,label in enumerate(LABELS,1)})
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers', type=int, default=2, choices=range(1,9))
    ap.add_argument('--output', type=Path, default=Path('output/school-pairs.json'))
    args = ap.parse_args()
    data, result = fixture()
    cases = [(i,k) for i in range(len(result['lessons'])) for k in ('room', 'teacher')]
    with ProcessPoolExecutor(max_workers=args.workers, initializer=setup) as pool:
        rows = []
        for item in pool.map(paired, cases):
            rows.append(item)
            if len(rows)%100 == 0:
                print(f'{len(rows)} / {len(cases)}',flush=True)
    digest = sha256(json.dumps([data,result],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    summary = summarize(rows)
    header = dict(synthetic=True, fixture='school_demo(22)', baseline_sha256=digest,
                  seconds=5, scope='day', event_period='first', workers=args.workers,
                  columns=['lesson','outage','direct','linked'], success=['status',*LABELS,'moves'],
                  move_columns=['lesson','new_start_zero_based','new_room'],
                  summary=summary)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('w',encoding='utf-8') as f:
        f.write(json.dumps(header, indent=2)[:-2]+',\n  "rows": [\n')
        f.write(',\n'.join('    '+json.dumps(row,ensure_ascii=False) for row in rows))
        f.write('\n  ]\n}\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
