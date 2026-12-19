"""Exercise real snapshots, API, independent checks, and publication guardrails."""
from io import BytesIO
import json
from zipfile import ZipFile

import pytest

from benchmarks.evidence import OUTPUT, render
from wfla.audit import audit
from wfla.web import create_app, project_archive


@pytest.fixture()
def site(tmp_path):
    app = create_app(tmp_path / 'repair.db', testing=True)
    client = app.test_client()
    response = client.get('/lab/repair')
    assert '载入 264' in response.text
    with client.session_transaction() as session:
        csrf = session['csrf']
    assert client.post('/lab/repair/demo', data={'csrf':csrf}).status_code == 302
    return app, client, csrf, app.extensions['store']


def preview(client, csrf, *, period=6, kind='teacher', code='演示MAT-1', scope='day',
            frozen=(), day=1, run=1):
    rows = [dict(kind=kind, resource=code, day=day, period=period)]
    return client.post(f'/lab/repair/{run}/preview',
                       data=dict(csrf=csrf, scope=scope, frozen=json.dumps(frozen),
                                 outages=json.dumps(rows)))


def test_preview_and_fork_do_not_overwrite_or_activate_parent(site):
    app, c, csrf, store = site
    assert '/lab/portable' in c.get('/lab').text
    assert '/lab/repair?run=1' in c.get('/run/1').text
    parent = store.run(1)
    original = store.get(1)
    page = c.get('/lab/repair?run=1')
    assert page.status_code == 200 and 'ANON-11-' not in page.text
    assert 'no-store' in page.headers['Cache-Control']
    out = preview(c, csrf).get_json()
    assert out['direct']['status']=='INFEASIBLE'
    assert out['report']['metrics']==dict(changed=2,retimed=2,student_periods=44,distance=2)
    assert len(store.list_runs()) == len(store.list_datasets()) == 1
    form = dict(csrf=csrf, ticket=out['ticket'])
    download = c.post('/lab/repair/1/download', data=form)
    assert download.status_code==200
    assert 'MAT-11-HL' in download.text and 'ANON-11-' not in download.text
    save = c.post('/lab/repair/1/save', data=form, follow_redirects=True)
    assert save.status_code==200 and '原方案 #1' in save.text
    assert store.run(1)==parent and store.get(1)==original
    child = store.run(2)
    assert child['dataset_id']==2 and child['result']['parent_run']==1
    assert not audit(store.get(2),child['result'])
    assert child['result']['repair']['changes']==out['report']['changes']
    assert c.get('/lab/repair/2/changes.csv').data == download.data
    assert c.get('/run/2/export/json').status_code==200
    with c.session_transaction() as session:
        assert session.get('dataset_id') != 2
    assert c.post('/lab/repair/1/save',data=form).status_code==400


def test_tickets_bound_to_user_run_and_expiry(site, monkeypatch):
    app,c,csrf,store=site
    out=preview(c,csrf,kind='room',code='A301').get_json()
    assert out['report']['metrics']['retimed']==0
    assert c.post('/lab/repair/demo',data=dict(csrf=csrf)).status_code==302
    form=dict(csrf=csrf,ticket=out['ticket'])
    assert c.post('/lab/repair/2/save', data=form).status_code==400
    other=app.test_client()
    other.get('/lab')
    with other.session_transaction() as session:
        token=session['csrf']
    assert other.post('/lab/repair/1/download',data=dict(form,csrf=token)).status_code==400
    monkeypatch.setattr('wfla.repair_web.monotonic',lambda:float('inf'))
    assert c.post('/lab/repair/1/save',data=form).status_code==400
    assert len(store.list_runs())==2


def test_no_save_on_invalid_or_locked(site):
    app,c,csrf,store=site
    assert c.post('/lab/repair/demo').status_code==400
    assert preview(c,csrf,period=0).status_code==400
    assert preview(c,csrf,code='missing').status_code==400
    assert preview(c,csrf,scope='open').status_code==400
    assert c.get('/lab/repair?run=abc').status_code==400
    assert c.get('/lab/repair?run=133').status_code==404
    assert c.post('/lab/repair/1/preview',data=dict(csrf=csrf,outages='{')).status_code==400
    out=preview(c,csrf,frozen=['MAT-11-HL__1::1']).get_json()
    assert out['report']['status']=='INFEASIBLE' and out['ticket'] is None
    assert c.post('/lab/repair/1/save',data=dict(csrf=csrf)).status_code==400
    assert len(store.list_runs())==1


def test_week_can_recover_when_general_search_expires(site,monkeypatch):
    _,c,csrf,_=site
    def timed_out(*args,**kw):
        return dict(status='UNKNOWN',metrics=None,changes=[],conflicts=[])
    monkeypatch.setattr('wfla.repair_web.solve', timed_out)
    args = dict(period=8,day=2,code='演示PHY-1')
    assert preview(c,csrf,**args).get_json()['ticket'] is None
    out=preview(c,csrf,scope='week',**args).get_json()
    assert out['report']['status']=='FEASIBLE' and out['report']['metrics']['retimed']==2
    assert out['ticket']


def test_store_insert_rolls_back(site):
    _,_,_,store=site
    with pytest.raises(KeyError):
        store.save_snapshot(store.get(1), {})
    assert len(store.list_runs())==len(store.list_datasets())==1


def test_elapsed_lessons_are_immutable_and_cannot_receive_moves(site):
    from wfla.repair_adapter import build_problem
    _, c, csrf, store = site
    original = store.run(1)['result']
    data = store.get(1)
    double = next(e for e in original['lessons'] if e['duration']==2)
    limit = double['start']+1
    p = build_problem(data,original,[],scope='week',earliest=limit)
    assert all(e['locked'] if e['start']<limit else min(e['starts'])>=limit for e in p['events'])
    day, period = divmod(limit,9)
    body = dict(csrf=csrf,earliest=limit,outages=json.dumps([
        dict(kind='room',resource=double['room'],day=day+1,period=period+1)]))
    assert c.post('/lab/repair/1/preview', data=body).json['report']['status']=='INFEASIBLE'
    assert c.post('/lab/repair/1/preview', data=dict(body,earliest='45')).status_code == 400


def test_saved_protections_survive_followup_repairs_and_manual_edits(site):
    _, c, csrf, store = site
    body = dict(csrf=csrf, earliest=5, frozen=json.dumps(['MAT-11-HL__1::1']),
                outages=json.dumps([dict(kind='room',resource='A301',day=2,period=1)]))
    found = c.post('/lab/repair/1/preview', data=body).json
    assert found['ticket']
    assert c.post('/lab/repair/1/save',data=dict(csrf=csrf,ticket=found['ticket'])).status_code==302
    saved=store.run(2)['result']
    assert saved['repair_earliest']==5 and len(saved['locks']) > 1
    assert preview(c,csrf,run=2).json['report']['status']=='INFEASIBLE'
    assert preview(c,csrf,run=2,period=3,kind='room',code='A301').json['ticket'] is None
    assert c.post('/run/2/adjust', data=dict(csrf=csrf, lesson='MAT-11-HL__1::1',
                                           day=1,period=4,room='A301')).status_code == 400
    assert len(store.list_runs())==2


def test_packaged_study_is_complete_and_offline():
    assert render() == OUTPUT.read_text(encoding='utf8')
    with ZipFile(BytesIO(project_archive())) as z:
        names={n.split('/',1)[1] for n in z.namelist()}
        assert {'wfla/repair264.json','repair/engine.py','benchmarks/school-pairs.json',
                'benchmarks/udine/results.json','repair/example/events.csv',
                'wfla/static/repair-evidence.html','benchmarks/reader.html'} <= names
        assert not any(n.endswith(('.ctt','.sol','.ectt','.sqlite3')) for n in names)
