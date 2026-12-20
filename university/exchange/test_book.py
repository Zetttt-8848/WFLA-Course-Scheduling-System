from io import BytesIO
from copy import deepcopy
import pytest
from openpyxl import load_workbook
from .workbook import admission,export_xlsx,read_json,import_xlsx,summary,TITLES,HEADERS,load_input
from ..campus.protocol import digest
from ..campus.fixtures import joint_demo,capacity_demo,cross_listed,concentration
from ..campus.schema import Invalid
from ..campus.runner import execute
from ..trials.profile import generate


@pytest.mark.parametrize("example",[joint_demo,cross_listed,concentration,lambda:generate("mit.edu")])
def test_workbook_as_real_solver_input(example):
    original=example()
    data=export_xlsx(original)
    doc=load_input(data)
    assert doc==original and digest(doc)==digest(original)
    assert summary(doc)==summary(original)
    if original["school_id"].endswith(".example"):
        r=execute(doc,mode="balanced")
        assert r["audit"]["valid"] and r["summary"]["pass_95"] is None


def test_missing_requests_and_verified_zero_are_different():
    d=joint_demo()
    d["population"]["enrolled_count"]=12
    d["students"].extend([deepcopy(d["students"][0]),dict(id="Anon",incomplete=True),
        dict(id="NoCourses",requests=[],min_credits=0,no_demand_reason="co-op")])
    data=import_xlsx(export_xlsx(d))
    assert digest(data)==digest(d)
    s=summary(data)
    assert (s["N"],s["zero_demand"],s["duplicates"],s["unaccounted"],s["incomplete"])==(5,1,1,6,1)
    d["evidence_type"]="real_full"
    assert summary(d)["formal_status"]=="unverified"
    assert execute(d)["summary"]["pass_95"] is None
    d["students"][4]["protected"]=True
    with pytest.raises(Invalid):
        admission(d)


@pytest.mark.parametrize("table,col,value",[("requests","student_id","no-match"),("options","section_id","no-match"),
     ("students","row_key","row-2"),("students","year","=2+3"),("teachers","id","name@example.invalid"),
     ("students","extra",'{"id":"guess"}'),("setup","enrolled_count",1),("sections","required","maybe"),
     ("requests","courses",'["unknown"]'),("published","option_id","fake")])
def test_reject_cell_tampering(table,col,value):
    book=load_workbook(BytesIO(export_xlsx(joint_demo())))
    sheet=book[TITLES[table]]
    sheet.cell(2,HEADERS[table].index(col)+1).value=value
    output=BytesIO()
    book.save(output)
    with pytest.raises(Invalid):
        import_xlsx(output.getvalue())


def test_bad_history_private_columns_identifiers_formulas_and_missing():
    for key,value in (("email","x@domain.example"),("name","NAME"),("id","Full Name"),
                      ("continued_sections",["A1"]),("first_name","X"),("tags",["123-45-6789"])):
        d=joint_demo()
        d["students"][0][key]=value
        with pytest.raises(Invalid):
            admission(d)
    for k in ("incident","prior_plan","history"):
        with pytest.raises(Invalid):
            admission(dict(joint_demo(),**{k:{}}))
    for obj in (b'{ "id":3, "id":9 }',b'{"x":1e5000}',b'{"x":NaN}',b'\xff'):
        with pytest.raises(Invalid):
            read_json(obj)
    with pytest.raises(Invalid):
        load_input(b"PKnot-a-valid-workbook")
    with pytest.raises(Invalid):
        load_input(export_xlsx())


def test_external_links_hidden_rows_cannot_change_population():
    for field in ("link","hidden","formula"):
        book=load_workbook(BytesIO(export_xlsx(joint_demo())))
        sheet=book[TITLES["students"]]
        if field=="link":
            sheet.cell(2,1).hyperlink="https://example.org"
        elif field=="hidden":
            sheet.sheet_state="hidden"
        else:
            sheet.cell(2,1).value="=RAND()"
        output=BytesIO()
        book.save(output)
        with pytest.raises(Invalid):
            load_input(output.getvalue())
