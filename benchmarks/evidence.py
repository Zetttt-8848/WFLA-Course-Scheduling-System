"""Build a double-clickable, network-free reader from frozen research records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .school import LABELS, SUCCESS, summarize
from wfla.repair_adapter import build_problem
from wfla.repair_demo import fixture
from repair import verify

BASE = Path(__file__).parent
OUTPUT = BASE.parent / 'wfla/static/repair-evidence.html'


def school_cases(recheck=False, late=False):
    data, result = fixture()
    raw = json.loads((BASE / 'school-pairs.json').read_text(encoding='utf8'))
    digest = sha256(json.dumps([data,result],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    rows = raw['rows']
    if raw['baseline_sha256'] != digest or raw['summary'] != json.loads(json.dumps(summarize(rows))):
        raise ValueError('School fixture or summary changed')
    if [(row[0], row[1]) for row in rows] != [(x['id'],k) for x in result['lessons'] for k in ('room','teacher')]:
        raise ValueError('Incomplete study design')
    if late:
        notice = json.loads((BASE / 'notice.json').read_text(encoding='utf8'))
        if sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest() != notice['source_rows_sha256']:
            raise ValueError('Late-notice study has a different baseline')
        for index, a, b in notice['deltas']:
            rows[index][2] = a or rows[index][2]
            rows[index][3] = b or rows[index][3]
        if notice['summary'] != json.loads(json.dumps(summarize(rows))):
            raise ValueError('Late-notice totals disagree')
    baseline = build_problem(data, result, [])
    by_id = {e['id']:e for e in baseline['events']}
    for lesson, kind, direct, linked in rows:
        source = by_id[lesson]
        token = 'room:'+source['room'] if kind == 'room' else next(
            r for r in source['resources'] if r.startswith('teacher:'))
        p = dict(baseline,outages=[dict(resource=token, slot=source['start'])])
        for single, entry in ((True,direct),(False,linked)):
            moves = []
            if entry[0] in SUCCESS:
                for key, t, r in entry[5]:
                    e = by_id[key]
                    if late and min(t,e['start']) < source['start']:
                        raise ValueError('Candidate moves a past lesson')
                    moves.append(dict(id=key, start=t, room=r, old_start=e['start'],
                                      old_room=e['room'], direct=key==lesson))
                if recheck:
                    report = dict(status=entry[0], metrics=dict(zip(LABELS,entry[1:5])), changes=moves)
                    errors = verify(p, report, direct=single)
                    if errors:
                        raise ValueError((lesson,kind,errors))
        detail = [[c['id'], c['old_start'], c['old_room'], c['start'], c['room']] for c in moves]
        yield [lesson,kind,direct[0],linked[0],*(linked[1:5] if len(linked)>1 else [None]*4),None,detail]


def public_cases():
    raw = json.loads((BASE / 'udine/results.json').read_text(encoding='utf8'))
    for record in raw['records']:
        linked = record['full']
        metrics = linked['metrics'] or {}
        detail = [[m['index'],m['shift'],m['room_changed']] for m in linked.get('moves',[])]
        yield [record['case'],record['outage'],record['direct']['status'],linked['status'],
               *(metrics.get(k) for k in LABELS),linked['delta'],detail]


def render(recheck=False):
    body = [list(school_cases(recheck)),list(public_cases()),list(school_cases(recheck,late=True))]
    for sample in body:
        for key, kind, a, b, _, count, *_ in sample:
            if 'UNKNOWN' in (a,b) or (a in SUCCESS and (b not in SUCCESS or count != 1)):
                raise ValueError(f'Update the disjoint categories for {key} {kind}')
    payload = json.dumps(body,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    return (BASE / 'reader.html').read_text(encoding='utf8').replace('__PAIRED_RECORDS__',payload)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Replay the school study and compare the frozen page')
    if parser.parse_args().verify:
        if OUTPUT.read_text(encoding='utf8') != render(True):
            raise SystemExit('Evidence reader is stale')
        print('Verified the frozen page and all successful school deltas.')
    else:
        OUTPUT.write_text(render(),encoding='utf8')
        print(OUTPUT)
