from copy import deepcopy

import pytest

from .room_run import panels,reference,manifest,build,resources,IDS,DEST,frozen


def test_only_382_can_gain_room_permission_and_seats():
    p=list(panels())[-1]
    assert p["increment"]==7
    d=build(p)
    a=frozen(p["source"])
    for x,y in zip(a["sections"],d["sections"]):
        if x["id"] in IDS:
            old=x["options"]
            assert y["options"][:len(old)]==old
            for new,z in zip(y["options"][len(old):],old,strict=True):
                assert new["capacity"]==47 and new["room"]==DEST
                assert new["teachers"]==z["teachers"] and new["pattern"]==z["pattern"]
        else:
            assert x==y
    before,_,plan=reference(p,d,manifest(p,d))
    assert before["valid"] and before["K"]==164
    for key in ("teachers","rooms","students"):
        bad=deepcopy(d)
        bad[key].pop()
        with pytest.raises(ValueError,match="Changed people"):
            resources(p,bad,before,plan)
    bad=deepcopy(d)
    bad["sections"][0]["options"][0]["capacity"]+=1
    with pytest.raises(ValueError,match="Extra seats"):
        resources(p,bad,before,plan)
