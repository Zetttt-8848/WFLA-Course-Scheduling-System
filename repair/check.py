"""Validate a published timetable and independently replay a proposed delta.

Plain Python only. An empty error list certifies feasibility and accounting, not
optimality. The original event declarations are immutable during replay.
"""
from collections import defaultdict


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def _code(v):
    return isinstance(v, str) and v.strip() == v and 0 < len(v) <= 256 and v.isprintable()


def _set_of(values, accepts):
    return isinstance(values, list) and all(map(accepts, values)) and len(set(values)) == len(values)


def _keys(d, keys, label):
    _require(isinstance(d, dict) and set(d) == set(keys.split()), f"{label} 字段缺失或含未识别字段")


def _declarations(p):
    _keys(p, 'days periods breaks rooms events blocked outages', '课表')
    days, stride = p['days'], p['periods']
    _require(_integer(days, 1, 31) and _integer(stride, 1, 96), '日历范围有误')
    _require(_set_of(p['breaks'], lambda n: _integer(n, 1, stride)), '休息边界有误')
    rooms = p['rooms']
    _require(isinstance(rooms, dict) and all(_code(k) and _integer(n, 1, 1000000)
                                             for k, n in rooms.items()), '教室编码或容量有误')
    events = p['events']
    _require(isinstance(events, list) and len(events) <= 20000, '课次格式或数量有误')
    ids, known = set(), {'room:' + r for r in rooms}
    for e in events:
        _keys(e, 'id start duration room size resources starts rooms locked', '课次')
        key = e['id']
        _require(_code(key) and key not in ids, '课次编码缺失或重复')
        ids.add(key)
        _require(_integer(e['duration'], 1, stride) and _integer(e['size'], 0, 1000000)
                 and type(e['locked']) is bool, f'{key} 连堂长度、人数或锁定标记有误')
        _require(_set_of(e['starts'], lambda v: _integer(v, 0, days*stride - 1)) and
                 type(e['start']) is int and e['start'] in e['starts'], f'{key} 起点有误')
        _require(_set_of(e['resources'], lambda r: _code(r) and not r.startswith('room:')),
                 f'{key} 资源编码有误')
        known.update(e['resources'])
        _require(_set_of(e['rooms'], lambda r: _code(r) and r in rooms) and
                 (e['room'] in e['rooms'] or (e['locked'] and e['rooms'] == [] and e['room'] == '')),
                 f'{key} 教室或授权房间有误')
    for field in ('blocked', 'outages'):
        _require(isinstance(p[field], list), f'{field} 应为列表')
        for b in p[field]:
            _keys(b, 'resource slot', field)
            _require(_code(b['resource']) and b['resource'] in known and
                     _integer(b['slot'], 0, days*stride-1), f'{field} 停用资源或节次无效')


def _occupy(p, assignments, outages):
    occupied, errors = {}, []
    blocked = {(b['resource'], b['slot']) for b in p['blocked'] + outages}
    stride = p['periods']
    for e in p['events']:
        key = e['id']
        t, r = assignments.get(key, (e['start'], e['room']))
        if type(t) is not int or t not in e['starts'] or r not in (e['rooms'] or ['']):
            errors.append(f'{key} 未获准的时段或房间')
            continue
        if r and p['rooms'][r] < e['size']:
            errors.append(f'{key} 教室容量不足')
        resources = e['resources'] + (['room:'+r] if r else [])
        for u in range(t, t + e['duration']):
            if u // stride != t // stride or (u > t and u % stride in p['breaks']):
                errors.append(f'{key} 连堂跨日或跨休息边界')
                break
            for name in resources:
                pair = name, u
                if pair in occupied:
                    errors.append(f'{key} 与 {occupied[pair]} 资源冲突 {name} @ {u}')
                if pair in blocked:
                    errors.append(f'{key} 使用停用资源 {name} @ {u}')
                occupied[pair] = key
    return errors


def validate(p):
    """Reject invalid baselines before a new outage is introduced."""
    _declarations(p)
    errors = _occupy(p, {}, [])
    if errors:
        raise ValueError('原表未通过检查 · ' + ' / '.join(errors[:5]))


def verify(problem, report, *, direct=False):
    """Replay all assignments against the input, ignoring solver internals."""
    try:
        validate(problem)
        p = problem
        _require(isinstance(report, dict) and report.get('status') in ('OPTIMAL', 'FEASIBLE')
                 and isinstance(report.get('changes'), list), '无可复核的方案')
        incidents = defaultdict(set)
        for b in p['outages']:
            incidents[b['slot']].add(b['resource'])
        by_id = {e['id']: e for e in p['events']}
        moves = {}
        retimed = affected = distance = 0
        for c in report['changes']:
            _keys(c, 'id old_start old_room start room direct', '调整项')
            _require(_code(c['id']) and c['id'] in by_id and c['id'] not in moves, '调整项重复或未知')
            e = by_id[c['id']]
            _require(type(c['old_start']) is int and c['old_start'] == e['start'] and
                     c['old_room'] == e['room'], '原表位置与调整项不符')
            t, r = c['start'], c['room']
            _require(type(t) is int and _code(r) and (t, r) != (e['start'], e['room']), '调整位置无效')
            hit = any(incidents[u].intersection(e['resources'] + ['room:'+e['room']])
                      for u in range(e['start'], e['start']+e['duration']))
            _require(c['direct'] is hit and not e['locked'] and (hit or not direct),
                     f"{e['id']} 直接影响标识错误或移动超出许可")
            moves[e['id']] = (t, r)
            retimed += t != e['start']
            affected += e['size']*e['duration']
            distance += abs(t - e['start'])
        expected = dict(retimed=retimed, changed=len(moves), student_periods=affected, distance=distance)
        _require(report.get('metrics') == expected and all(type(v) is int for v in report['metrics'].values()),
                 '报告指标与实际变更不符')
        return _occupy(p, moves, p['outages'])
    except ValueError as ex:
        return [str(ex)]
