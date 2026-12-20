from itertools import permutations,product
from .matching import match
from .fixtures import capacity_demo,section,option
from .runner import execute
from .choices import Instance


def test_all_identity_multisets_against_enumeration():
    people=list("abcd")
    packages=[{},{"one":"A"},{"one":"B"}]
    for prev in product(range(3),repeat=3):
        historical={u:packages[i] for u,i in zip(people,prev)}
        # One person is new and must never be penalized for lacking an old package.
        for current in product(range(3),repeat=4):
            values=[packages[i] for i in current]
            actual=match(people,values,historical)
            minimum=min(sum(historical[u]!=x for u,x in zip(people[:3],order))
                        for order in permutations(values))
            assert minimum==sum(historical[u]!=actual[u] for u in historical)
            assert sorted(map(str,actual.values()))==sorted(map(str,values))


def test_decoded_reassignments_equal_expanded_model_and_individual_locks():
    d=capacity_demo(4,8)
    d["sections"].append(section("A2","A",[option("second","M2","R","T",4)],required=True))
    d["published"]["A2"]="second"
    b=execute(d,mode="published")
    before=b["solver"]["plan"]
    d["sections"][0]["options"][0]["capacity"]=3
    d["sections"][1]["options"][0]["capacity"]=5
    d["rooms"][0]["capacity"]=5
    a_id=next(k for k,x in b["audit"]["outcomes"].items() if "A1" in x["sections"])
    z_id=next(k for k,x in b["audit"]["outcomes"].items() if "A2" in x["sections"])
    members=list(before["assignments"])
    inst=Instance(d,before=before,locked_people={a_id,z_id})
    assert sorted(map(len,inst.groups(match_before=True)))==[1,1,6]
    for mode in ("coverage","balanced"):
        for new,full in ((False,True),(True,False),(False,False)):
            b=execute(d,mode=mode,before=before,preserve=members,match_before=new,expand=full,
                      locked_people=[a_id,z_id],retain=True)
            assert b["solver"]["status"]=="OPTIMAL" and b["audit"]["K"]==8
            actual=b["solver"]["plan"]["assignments"]
            for u in (a_id,z_id):
                assert actual[u]==before["assignments"][u]
            objectives={x["name"]:x["value"] for x in b["solver"]["stages"]}
            assert sum(actual[u]!=before["assignments"][u] for u in members)==objectives["student_changes"]==1
