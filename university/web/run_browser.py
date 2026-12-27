"""Serve small windows of the public simulation ledger without exposing any local desk state."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache

from .projection import research

PAGE=25


def ratio_category(row):
    k,n,h=(row.get(k) for k in ("K","N","hard_violations"))
    if (type(k) is not int or type(n) is not int or n<=0 or not 0<=k<=n or
            type(h) is not int or h<0):
        return "unknown"
    return "reached" if h==0 and 100*k>=95*n else "below"


@lru_cache(maxsize=1)
def overview():
    result=research()
    schools={}
    for key,source in result["schools"].items():
        rows=source["public"]
        item={k:v for k,v in source.items() if k!="public"}
        item["simulations"]=dict(count=len(rows),page_size=PAGE,
                               versions=sorted(Counter(r["run_id"] for r in rows).items()),
                               outcomes=dict(Counter(map(ratio_category,rows))))
        schools[key]=item
    return {**result,"schools":schools}


def page(school,version="",q="",outcome="all",p="1"):
    if (school not in research()["schools"] or type(p) is not str or not p.isascii() or
            not 1<=len(p)<=6 or not p.isdecimal() or p.startswith("0")
            or outcome not in ("all","below","reached","unknown","impact","impossible")
            or len(q)>96 or len(version)>180):
        raise ValueError("Invalid simulation query")
    if version and version not in dict(overview()["schools"][school]["simulations"]["versions"]):
        raise ValueError("Unknown experiment")
    rows=research()["schools"][school]["public"]
    term=q.strip().casefold()
    number=int(p)
    start=(number-1)*PAGE
    hits=0
    chosen=[]
    for r in rows:
        if version and r["run_id"]!=version:
            continue
        if term and not any(term in str(r.get(k,"")).casefold() for k in
                ("term","scenario_id","setting","method","run_id","status")):
            continue
        if outcome=="impossible":
            if not r.get("retention"):
                continue
        elif outcome=="impact":
            if not r["affected"]:
                continue
        elif outcome!="all" and ratio_category(r)!=outcome:
            continue
        if start<=hits<start+PAGE:
            chosen.append({**r,"outcome":ratio_category(r)})
        hits+=1
    pages=max(1,(hits+PAGE-1)//PAGE)
    if number>pages:
        raise ValueError("Invalid page number")
    return dict(school=school,total=len(rows),matches=hits,page=number,pages=pages,page_size=PAGE,rows=chosen)
