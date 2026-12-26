from .color_ledger import ARCHIVE,read,fleet,rows,progress_rows


def test_closes_all_earlier_holes_without_interpreting_periods_as_people():
    data=list(rows(read(ARCHIVE)))
    assert len(data)==360 and all(x["exact"] and x["lower"]==x["upper"] for x in data)
    assert all(x["upper"]==x["v5_count"]-int(x["searched"]) for x in data)
    assert sum(x["searched"] for x in data)==9
    assert all(x["recovered"]>=x["required"] for x in data)
    assert sum(x["elapsed_s"] is None for x in data)==351
    bytarget={e["target"]:e for e in fleet(data)}
    for target,n in [(95,17),(100,18)]:
        s=bytarget[target]
        assert s["minimum_count_lower"]==s["room_count_upper"]==n
        sizes=[int(x) for x in s["sizes"].split(" / ")]
        for x in data:
            if x["target"]==target:
                needed=[int(k) for k in x["capacities"].split(" / ")]
                assert len(needed)<=n and all(a<=b for a,b in zip(sorted(needed,reverse=True),sizes))
    for p in progress_rows():
        assert all(p.get(k) is None for k in ("N","K","hard_violations","pass_95","affected","recovered","newly_unserved"))
