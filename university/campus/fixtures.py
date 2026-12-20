"""Small, fictitious systems with known bounds. No institutional input is imputed."""
from copy import deepcopy


def slot(days,start,end,**details):
    return dict(days=days,start=start,end=end,**details)


def option(name,period,room,teacher,seats):
    return dict(id=name,pattern=period,room=room,
                teachers=teacher if isinstance(teacher,list) else [teacher],capacity=seats)


def section(key,cid,options,component="LEC",intensity=3,**details):
    return dict(id=key,course=cid,component=component,options=options,intensity=intensity,
                intensity_source="synthetic ordinal proxy, not measured",**details)


def person(uid,requests,**kwargs):
    p=dict(id=uid,majors=["General"],year="1",disciplines=["Common"],campus="Central",
           requests=[dict(id=f"R{i+1}",courses=[c]) for i,c in enumerate(requests)],
           min_credits=3*len(requests),max_credits=3*len(requests))
    p.update(kwargs)
    return p


def building(key,capacity=100,building="Centre",campus="Central",features=None):
    return dict(id=key,capacity=capacity,building=building,campus=campus,features=features or [])


def staff(key,qualified,**kwargs):
    return {**dict(id=key,qualified=qualified,max_minutes=20000),**kwargs}


def course(key,**kwargs):
    return {**dict(id=key,components=["LEC"],credits=3),**kwargs}


def system(school,n):
    return dict(schema="campus-1",school_id=school+".example",term="2026-fall",scenario_id="normal",
                evidence_type="synthetic",population=dict(enrolled_count=n),
                calendar=dict(first="2026-09-07",last="2026-09-18",breaks=[],overrides=[],windows=[]),
                patterns={"M1":[slot("M","09:00","10:00")],"M2":[slot("M","10:00","11:00")],
                          "M3":[slot("M","11:00","12:00")],"T1":[slot("T","09:00","10:00")],
                          "W1":[slot("W","09:00","10:00")]},travel={},
                courses=[],teachers=[],rooms=[],sections=[],students=[])


def capacity_demo(seats=90,n=100):
    """Every person needs the same course. Change seats only as a separate budget."""
    d=system("one-hall",n)
    if seats!=90 or n!=100:
        d["scenario_id"]=f"seats-{seats}-n-{n}"
    d.update(rooms=[building("R",seats)],teachers=[staff("T",["A"])],
             courses=[course("A")],
             sections=[section("A1","A",[option("only","M1","R","T",seats)],required=True)],
             students=[person(f"S{i:05}",["A"]) for i in range(n)],published={"A1":"only"})
    return d

def registration_budget(delta=0,*,redistribute=False):
    """Separate permissions on the fixed roster. No extra teacher, room, or minute."""
    if type(delta) is not int or not 0<=delta<=2 or redistribute and delta:
        raise ValueError("Use a separate limit change or a transfer")
    d=registration_demo()
    first,second=d["sections"][:2]
    label="move" if redistribute else "plus-"+str(delta)
    d["scenario_id"]="cohort-"+label
    ceiling=14+delta
    d["seat_pools"]=[dict(id="combined",sections=["A1","A2"],capacity=ceiling,
                          max_offered=ceiling,source="explicit synthetic limit "+label)]
    if not redistribute:
        d["seat_expansion"]=dict(budget=delta,source="synthetic separate capacity authorization")
    for shift in range(1,3 if redistribute else 1+delta):
        a,b=first["options"][0],second["options"][0]
        first["options"].append(dict(a,id=f"raise-{shift}",capacity=a["capacity"]+shift,
                                     **({} if redistribute else {"increase_from":a["id"]})))
        if redistribute:
            second["options"].append(dict(b,id=f"lower-{shift}",capacity=b["capacity"]-shift))
    return d


def joint_demo(n=4):
    """Three options and one fixed class. Only one option avoids both resource clashes."""
    d=system("joint",n)
    d.update(rooms=[building("R",n),building("L",n)],
             teachers=[staff("T",["A","B"]),staff("U",["A","B"])],
             courses=[course("A"),course("B")],
             sections=[section("A1","A",[option("fixed","M1","R","T",n)],locked="fixed"),
                       section("B1","B",[option("same_teacher","M1","L","T",n),
                                         option("same_room","M1","R","U",n),
                                         option("move","M2","L","U",n)],required=True)],
             students=[person(f"S{i:05}",["A","B"]) for i in range(n)],
             published={"A1":"fixed","B1":"move"})
    return d


def cross_listed(eligible=5):
    d=system("linked",34)
    d.update(rooms=[building("R",30),building("L",34,features=["lab","step_free"])],
             teachers=[staff("T",["A:LEC"]),staff("U",["A:LAB"])],
             courses=[course("A",aliases=["X"],components=["LEC","LAB"],contact_minutes={"LAB":120})],
             sections=[section("A1","A",[option("joint","M1","R","T",30)],link="red",
                               reserves={"cohort":5},required=True),
                       section("L1","A",[option("practical","T1","L","U",34)],"LAB",
                               link="red",features=["lab"],required=True)],
             students=[person(f"S{i:05}",["A" if i%2==0 else "X"],tags=["cohort"] if i<eligible else [])
                       for i in range(34)],published={"A1":"joint","L1":"practical"})
    return d


def concentration(n=12,side="both"):
    if side not in ("both","student","teacher"):
        raise ValueError("Expected both, student, teacher")
    d=system("load-"+side,n)
    d["rooms"]=[building("R",n)]
    d["courses"]=[course(c) for c in "ABC"]
    d["teachers"]=([staff(c,[c]) for c in "ABC"] if side=="student"
                   else [staff("T",list("ABC"))])
    d["students"]=[person(f"S{i:05}","ABC"[i%3] if side=="teacher" else "ABC") for i in range(n)]
    for i,c in enumerate("ABC"):
        instructor=c if side=="student" else "T"
        choices=[option("block",f"M{i+1}","R",instructor,n)]
        if i:
            choices.append(option("spread",("T1" if i==1 else "W1"),"R",instructor,n))
        d["sections"].append(section(c+"1",c,choices,intensity=5,required=True))
    d["published"]={c+"1":"block" for c in "ABC"}
    return d


def hidden_group(*,fallback=True):
    """A 1% group is the sole user of a vulnerable facility. All people are explicit."""
    d=system("unequal",10000)
    d["rooms"]=[building(f"R{j}",100) for j in range(99)]+[building("LAB",100,features=["lab"])]
    d["courses"]=[course("A"),course("B",components=["LAB"])]
    d["published"]={}
    for i in range(100):
        lab=i==99
        name="B" if lab else "A"
        ref=f"S{i}"
        t=f"T{i}"
        d["teachers"].append(staff(t,[name]))
        d["sections"].append(section(ref,name,[option("start","M1","LAB" if lab else f"R{i}",t,100)],
                                     component="LAB" if lab else "LEC",features=["lab"] if lab else []))
        d["published"][ref]="start"
        for j in range(100):
            d["students"].append(person(f"U{i:02}-{j:02}",[name],majors=["Lab" if lab else "Standard"]))
    if fallback:
        # The multifunction room and spare Tuesday window exist before registration.
        d["rooms"][0]["features"]=["lab"]
        d["sections"][-1]["options"].append(option("existing-fallback","T1","R0","T99",100))
    return d


def copy_case(doc,scenario):
    new=deepcopy(doc)
    new["scenario_id"]=scenario
    return new

def registration_demo():
    """Two reserved introductory cohorts sharing a lecture, plus a third approved path."""
    d=system("registration",14)
    source="synthetic paired-section authorization"
    groups=[("Red",6,"D1",3),("Blue",6,"D2",3),("Green",2,None,4)]
    rules=[dict(id=g,sections=["A1",lab] if lab else ["A2"],credits=u,
                source=source,any_tags=[g],requires_tags=["Admitted"],excludes_tags=["NoPermit"])
           for g,n,lab,u in groups]
    rules[1]["allowed_courses"]=["X"]
    d["courses"]=[course("A",aliases=["X"],additional_components=["DIS"],registration_sets=rules),course("B")]
    d["rooms"]=[building("Hall",14),building("Class",6)]
    d["teachers"]=[staff("Instructor",["A","B"]),staff("Assistant",["A:DIS"])]
    for sid,topic,kind,period,room,person_id,n in [
        ("A1","A","LEC","M1","Hall","Instructor",10),
        ("A2","A","LEC","M2","Hall","Instructor",4),
        ("D1","A","DIS","T1","Class","Assistant",6),
        ("D2","A","DIS","W1","Class","Assistant",6),
        ("B1","B","LEC","M3","Hall","Instructor",14)]:
        d["sections"].append(section(sid,topic,[option("class",period,room,person_id,n)],kind,required=True))
    d["published"]={s["id"]:"class" for s in d["sections"]}
    for label,n,_,units in groups:
        for j in range(n):
            p=person(label+str(j),["X" if label=="Blue" else "A","B"],tags=["Admitted",label],
                     majors=[label],min_credits=units+3,max_credits=units+3,
                     atomic_requests=[dict(id="paired",requests=["R1","R2"],source=source)])
            d["students"].append(p)
    return d
