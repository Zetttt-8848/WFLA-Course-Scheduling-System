"""Preview on immutable snapshots, then re-audit before atomic local save."""
import io
import json
import secrets
import threading
from time import monotonic

from flask import Blueprint, abort, current_app, redirect, render_template, request, send_file, session, url_for

from repair import solve
from .io import csv_bytes
from .exchange import suggest_exchange
from .repair_adapter import apply_repair, audit_replay, build_problem
from .repair_demo import fixture
from .schema import day_period

repair_ui = Blueprint("repair_ui", __name__, url_prefix="/lab/repair")
SUCCESS = {"OPTIMAL", "FEASIBLE"}


class Tickets:
    """Bounded, process-local previews. No roster or proposed delta in cookies."""
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()

    def put(self, run_id, payload):
        key = secrets.token_urlsafe(24)
        with self.lock:
            if len(self.items) >= 64:
                self.items.pop(next(iter(self.items)))
            self.items[key] = (session['csrf'], run_id, monotonic()+1800, payload)
        return key

    def get(self, run_id, *, consume=False):
        key = request.form.get('ticket')
        with self.lock:
            preview = self.items.get(key)
            if not preview or preview[:2] != (session['csrf'], run_id) or preview[2] < monotonic():
                abort(400, description='预览已过期或与原课表不符，请重新计算。')
            if consume:
                del self.items[key]
            return preview[3]


@repair_ui.after_request
def private(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


def _store():
    return current_app.extensions['store']


def _source(run_id):
    run = _store().run(run_id)
    if not run or run['state'] not in SUCCESS:
        abort(404)
    return run, _store().get(run['dataset_id']), run['result']


def _catalog(data, result):
    sections = {s['id']: s for s in result['sections']}
    lessons = []
    for e in result['lessons']:
        s = sections[e['section']]
        lessons.append(dict(id=e['id'], start=e['start'], duration=e['duration'], room=e['room'],
                            teacher=s['teacher'], size=len(s['students'])))
    teachers = {s['teacher'] for s in sections.values()}
    teachers.update(a['teacher'] for a in data['activities'] + data['events'] if a['teacher'])
    return dict(days=data['config']['days'], periods=data['config']['periods_per_day'],
                earliest=result.get("repair_earliest", 0), protectedIds=[r["id"] for r in result.get("locks", [])],
                rooms=sorted(r['id'] for r in data['rooms']), teachers=sorted(teachers), lessons=lessons)


def _best_available(problem, scope, direct, report):
    """Don't lose a verified incumbent when a larger search times out."""
    if report['status'] not in ('FEASIBLE', 'UNKNOWN'):
        return report
    candidates = [r for r in (report, direct) if r['status'] in SUCCESS]
    if scope == 'week':
        exchange = suggest_exchange(problem)
        if exchange:
            candidates.append(exchange)
    if not candidates:
        return report
    def objective(r):
        return tuple(r['metrics'][k] for k in ('retimed','changed','student_periods','distance'))
    # Even an optimal restricted result is only a witness in the larger scope.
    return dict(min(candidates, key=objective), status='FEASIBLE')


@repair_ui.get("")
def page():
    runs = [r for r in _store().list_runs() if r['state'] in SUCCESS]
    run_id = request.args.get('run', type=int) if 'run' in request.args else (runs[0]['id'] if runs else None)
    if 'run' in request.args and not run_id:
        abort(400)
    run = catalog = error = None
    if run_id:
        run, data, result = _source(run_id)
        if not any(r['id'] == run_id for r in runs):
            runs.insert(0, run)
        try:
            build_problem(data, result, [])
            catalog = _catalog(data, result)
        except ValueError as ex:
            error = str(ex)
    return render_template("lab/repair.html", runs=runs, run=run, catalog=catalog,
                           meta=("临时调课",), error=error)


@repair_ui.post("/demo")
def demo():
    data, result = fixture()
    run_id = _store().save_snapshot(data, result)
    return redirect(url_for('.page', run=run_id))


@repair_ui.post("/<int:run_id>/preview")
def preview(run_id):
    _, data, result = _source(run_id)
    try:
        outages = json.loads(request.form.get('outages', '[]'))
        frozen = json.loads(request.form.get('frozen', '[]'))
        scope = request.form.get('scope', 'day')
        raw_cutoff = request.form.get('earliest', '0')
        if not raw_cutoff.isdecimal() or len(raw_cutoff)>4:
            raise ValueError('请核对最早可调整的节次。')
        earliest = int(raw_cutoff)
        if (not isinstance(outages, list) or not 1 <= len(outages) <= 1000
                or any(not isinstance(b, dict) or set(b) != {'kind','resource','day','period'}
                       for b in outages)):
            raise ValueError('请提供 1 至 1000 项停用记录，每项填写类型、资源、星期和节次。')
        problem = build_problem(data, result, outages, scope=scope, frozen=frozen, earliest=earliest)
        direct = solve(problem, direct=True)
        if direct['status'] in SUCCESS and audit_replay(data, result, problem, direct, direct=True):
            raise ValueError("直接调整未通过原表复核。")
        report = _best_available(problem, scope, direct, solve(problem))
        ticket = None
        if report['status'] in SUCCESS:
            if audit_replay(data, result, problem, report):
                raise ValueError('候选方案未通过学校规则复核。')
            ticket = current_app.extensions['repair_tickets'].put(run_id, (outages, frozen, scope, earliest, report))
        return dict(report=report, direct=direct, ticket=ticket)
    except (json.JSONDecodeError, RecursionError):
        return dict(error='表单数据格式有误。'), 400
    except ValueError as ex:
        return dict(error=str(ex)), 400


def _checked(run_id, *, consume=False):
    _, data, result = _source(run_id)
    outages, frozen, scope, earliest, report = current_app.extensions['repair_tickets'].get(run_id, consume=consume)
    try:
        copy, candidate = apply_repair(data, result, outages, report, scope=scope, frozen=frozen, earliest=earliest)
    except ValueError as ex:
        abort(400, description=str(ex))
    candidate['parent_run'] = run_id
    return copy, candidate


@repair_ui.post("/<int:run_id>/save")
def save(run_id):
    copy, candidate = _checked(run_id, consume=True)
    copy['config']['title'] = f"调课副本 · 原方案 #{run_id}"
    new_id = _store().save_snapshot(copy, candidate)
    return redirect(url_for('run_page', run_id=new_id))


def _changes_csv(data, result):
    lessons = {e['id']: e for e in result['lessons']}
    sections = {s['id']: s for s in result['sections']}
    rows = []
    for c in result['repair']['changes']:
        lesson = lessons[c['id']]
        section = sections[lesson['section']]
        d, p = day_period(data, c['old_start'])
        d2, p2 = day_period(data, c['start'])
        rows.append({'课次':c['id'], '调整原因':'直接停用' if c['direct'] else '联动',
                     '原星期':d, '原起始节':p, '原教室':c['old_room'],
                     '新星期':d2, '新起始节':p2, '新教室':c['room'],
                     '连续节数':lesson['duration'], '教师代号':section['teacher'],
                     '班级人数':len(section['students'])})
    if not rows:
        return '课次,调整原因,原星期,原起始节,原教室,新星期,新起始节,新教室,连续节数,教师代号,班级人数\r\n'.encode('utf-8-sig')
    return csv_bytes(rows)


@repair_ui.post("/<int:run_id>/download")
def download(run_id):
    data, candidate = _checked(run_id)
    return send_file(io.BytesIO(_changes_csv(data, candidate)), as_attachment=True,
                     download_name=f'WFLA-repair-from-{run_id}.csv', mimetype='text/csv')


@repair_ui.get("/<int:run_id>/changes.csv")
def saved_changes(run_id):
    _, data, candidate = _source(run_id)
    if candidate.get('method') != 'repair':
        abort(404)
    from .audit import audit
    if audit(data, candidate, candidate.get('locks')):
        abort(400)
    return send_file(io.BytesIO(_changes_csv(data, candidate)), as_attachment=True,
                     download_name=f'WFLA-repair-{run_id}.csv', mimetype='text/csv')
