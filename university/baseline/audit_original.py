from collections import Counter
from statistics import median
from datetime import datetime
import json,math,zipfile,csv,re,sys
from pathlib import Path
from openpyxl import load_workbook
def read(n):return json.loads(Path(n+'.json').read_text('utf8'))
p=read('payload')
path=Path(sys.argv[1] if len(sys.argv)>1 else 'report.xlsx')
assert zipfile.ZipFile(path).testzip() is None
wb=load_workbook(path,data_only=True)
wf=load_workbook(path,data_only=False,read_only=True)
assert len(wb.sheetnames)==11
names=wb.sheetnames
for s in wb:
    assert not [c.coordinate for row in s for c in row if c.data_type=='e']
    if s.title!='调研总览':
        assert len(s.tables)==1 and all(t.autoFilter is not None for t in s.tables.values())
        if s.title!='分年统计':assert s.freeze_panes
def rows(s,i=2):return list(wb[s].values)[i-1:]
def same(a,b):
    assert a==b,(a,b)
def date(v):return v.date().isoformat() if v else None
def time(v):return v.strftime('%H:%M') if v else None
basis=rows('调研总览',1)
same(basis[5][1:],(41,32,9,41,30,40))
same(basis[8][1:],(97,86,86,84,85,79))
same(basis[12][1:6],(241,1465,1351,1483,1367))
assert math.isclose(basis[12][6],1142/1367)
for s,row in zip(p['schools'],rows('逐校对照'),strict=True):
    same((row[0],row[1],date(row[3]),date(row[4])),(s['rank'],s['cn'],s['calendar']['first'],s['calendar']['last']))
    same(row[5:9],(sum(b['kind']=='section' for b in s['blocks']),sum(b['kind']=='standard' for b in s['blocks']),len(s['majors']),sum(all(m['years']) for m in s['majors'])))
    assert {'计算机相关','经济学相关'} <=set(m['field'] for m in s['majors'])
    assert row[5] and row[8]
for (s,m),row in zip([(s,m) for s in p['schools'] for m in s['majors']],rows('专业与年级'),strict=True):
    same(row[:3],(s['rank'],s['cn'],m['name']))
    same(row[3:7],tuple(m['years']))
    same(row[7],sum(bool(t) for t in m['years']))
    same(row[8:10],(m['edition'],m['other']))
    same(row[13],m['field'])
for j,s in enumerate(p['schools']):
    r=rows('分年统计',14)[j]
    same(r[0],s['cn'])
    same(r[2:6],tuple(sum(bool(m['years'][i]) for m in s['majors']) for i in range(4)))
    same(r[7],sum(y is None for m in s['majors'] for y in m['years']))
for r in rows('分年统计')[:3]:
    ms=[(s['id'],m) for s in p['schools'] for m in s['majors'] if m['field']==r[0]]
    same(len(set(i for i,m in ms)),r[1])
    same(sum(all(m['years']) for i,m in ms),r[7])
    same(len(set(i for i,m in ms if all(m['years']))),r[8])
    assert math.isclose(r[9],sum(r[3:7])/4/r[2])
for (s,b),row in zip([(s,b) for s in p['schools'] for b in sorted(s['blocks'],key=lambda b:b['kind'])],rows('周课时段'),strict=True):
    same((row[0],row[1],row[3],time(row[4]),time(row[5]),row[7],row[8]),(s['rank'],s['cn'],b['days'],b['start'],b['end'],b['label'],b['term']))
    same(row[6],(row[5].hour-row[4].hour)*60+row[5].minute-row[4].minute)
for r,x in zip(rows('班次明细'),p['detail'],strict=True):
    same(r[2:10],tuple(x[k] for k in ['subject','course','ref','section','type','index','total','days']))
    same((time(r[10]),time(r[11]),r[12],date(r[13]),date(r[14])),(x['start'],x['end'],x.get('minutes'),x['first'],x['last']))
    same(r[15],('齐全' if x['complete'] else '待核'))
bygroup={}
for r in rows('班次明细'):bygroup.setdefault(r[0],[]).append(r)
for a,b in zip(rows('学科统计'),rows('日常分布'),strict=True):
    g=bygroup[a[0]]
    timed=[r for r in g if r[10]]
    refs=Counter(r[4] for r in g)
    missing=set(r[4] for r in g if not r[10])
    same(a[3:14],(len(set(r[3] for r in g)),len(refs),len(refs)-len(missing),len(missing),sum(v>1 for v in refs.values()),len(g),len(timed),len(g)-len(timed),median(r[12] for r in timed),min(r[10] for r in timed),max(r[11] for r in timed)))
    same(b[3:9],(len(timed),*[sum(r[12]==v for r in timed) for v in (50,75,80,110)],sum(r[12]>110 for r in timed)))
    same(b[10:17],tuple(sum(d in r[9] for r in timed) for d in "MTWRFSU"))
    same(b[17],sum(len(r[9]) for r in timed));same(b[19],0)
for r in rows('按课号分层'):
    l,h=map(int,r[3].split('–'))
    g=[m for m in bygroup[r[0]] if l<=int(m[3].split()[-1])<=h]
    t=[m for m in g if m[10]]
    same(r[5:14],(len(set(m[3] for m in g)),len(set(m[4] for m in g)),len(g),len(t),len(g)-len(t),median(m[12] for m in t),min(m[10] for m in t),max(m[11] for m in t),sum(m[12]>90 for m in t)))
for i,z in enumerate(p['benchmark']):
    a=rows('组合检验')[i]
    with open("experiment/cases_%s_%s.csv"%(z["id"],len(z["fields"])),encoding="utf-8-sig") as f:
        scores=Counter((r[-3],r[-2],bool(r[-1])) for r in list(csv.reader(f))[1:])
    same(a[3],sum(scores.values()));same(a[4],scores['1','1',True]);same(a[6],a[4]+scores['0','1',True]);same(a[9],scores['0','0',False]);assert math.isclose(a[7],a[6]/a[3]);same(a[12],basis[16+i][-1])
    same(a[12],"仅时间达标" if a[7]>=.95 else "未达标")
links=set()
count=0
for s in wf:
    for r in s:
        for c in r:
            if c.data_type=='f':
                count+=1
                assert '#REF!' not in c.value
                if 'HYPERLINK(' in c.value:
                    links.add(c.value.split('"')[1])
                    assert wb[s.title][c.coordinate].value.endswith('↗')
urls=set(re.findall(r'"(https?://[^"]+)"',json.dumps(p)))
same(urls-links,set())
print("PASS",len(names),"sheets",count,"formulas",len(links),"distinct links",len(p['detail']),"meeting rows",sum(z['cases'] for z in p['benchmark']),"cases")
