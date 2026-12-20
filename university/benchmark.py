"""Reproduce the pre-enrollment screen on the extracted, public 2026 snapshot.
Run: python benchmark.py meetings.json output_dir
No student demand, enrollment, admission, prerequisite, credit or seat assumptions.
"""
from collections import defaultdict
from itertools import product, combinations
from datetime import date, timedelta
from pathlib import Path
import csv, json, sys

if __package__:
    from .timetable import Meeting, Bundle, choose
else:
    from timetable import Meeting, Bundle, choose

def keydate(d):
    return date.fromisoformat(d).toordinal()

def independently_compatible(x,y):
    # Pairwise oracle built directly from raw dates and HH:MM strings.
    if x["end"] <= y["start"] or y["end"] <= x["start"]:
        return True
    a=max(keydate(x["first"]),keydate(y["first"]))
    b=min(keydate(x["last"]),keydate(y["last"]))
    for t in range(a,min(b+1,a+7)):
        day="MTWRFSU"[date.fromordinal(t).weekday()]
        if day in x["days"] and day in y["days"]:
            return False
    return True

def simulate(rows, dest):
    stats=[]
    for campus,bio,last in ((15,"BIOMG","2026-12-07"), (39,"MCB","2026-12-09")):
        sections=defaultdict(list)
        for x in rows:
            if x["id"]==campus:
                sections[x['ref']].append(x)
        bycourse=defaultdict(list)
        subjects=defaultdict(set)
        raw={}
        for ref,items in sorted(sections.items(),key=lambda s:int(s[0])):
            if not any(x['type']==('LEC' if campus==15 else 'Lecture') for x in items):
                continue
            if not all(x['start'] and x['end'] and x['days'] and not x.get("omit")
                       and x['first']=='2026-08-24' and x['last']==last for x in items):
                continue
            x=items[0]
            bycourse[x['course']].append(Bundle(ref,tuple(Meeting.read(m) for m in items)))
            subjects[x['subject']].add(x['course'])
            raw[ref]=items
        invalid={r for r,ms in raw.items() if any(not independently_compatible(x,y)
                 for x,y in combinations(ms,2))}
        clashes={frozenset((r,s)) for r,s in combinations(raw,2)
                 if any(not independently_compatible(x,y) for x in raw[r] for y in raw[s])}
        def valid(refs):
            return not invalid.intersection(refs) and not any(frozenset(p) in clashes
                   for p in combinations(refs,2))

        for fields in (["CS","ECON","MATH"],["CS","ECON","MATH",bio]):
            total=base=success=0
            pools=[sorted(subjects[k]) for k in fields]
            with (dest/f'cases_{campus}_{len(fields)}.csv').open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f)
                w.writerow(fields+['first_ref_fits','any_ref_fits','selected_refs_or_empty'])
                for courses in product(*pools):
                    domain={k:bycourse[k] for k in courses}
                    first=valid([d[0].ref for d in domain.values()])
                    witness=choose(domain)
                    oracle=any(valid([b.ref for b in choices]) for choices in product(*domain.values()))
                    if (witness is not None)!=oracle or (witness and (
                        not valid(list(witness.values())) or set(witness)!=set(courses) or
                        not all(witness[k] in {b.ref for b in domain[k]} for k in courses))):
                        raise RuntimeError(f'Independent enumeration mismatch: {campus} {courses}')
                    total+=1
                    base+=first
                    success+=oracle
                    w.writerow([*courses,int(first),int(oracle),' '.join(witness[k] for k in courses) if witness else ''])
            assert 0<total and base<=success
            stats.append(dict(id=campus,fields=fields,pool=list(map(len,pools)),
                              cases=total,baseline=base,success=success))
    return stats

if __name__=='__main__':
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=True,parents=True)
    rows=json.loads(Path(sys.argv[1]).read_text('utf8'))
    stats=simulate(rows,dest)
    (dest/'benchmark.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    for z in stats:
        print(z,round(z['success']/z['cases']*100,3))
