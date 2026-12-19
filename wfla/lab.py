"""Local, read-only extensions to the scheduler. No uploaded file is saved here."""
import csv
import json
import math
from pathlib import Path

from flask import Blueprint, abort, current_app, render_template, request, send_file

from bridge import analyze, read_csv, resolve_lunch
from scenario import pairs, replay
from .audit import audit
from .io import timetable_rows

ROOT = Path(__file__).resolve().parent.parent
lab = Blueprint("lab", __name__, url_prefix="/lab")

# Name, description, illustration
PILOT = {
    "log": ("走廊观察簿", "按铃声记录七分钟", "pulse"),
    "od": ("第四节去向", "核对起点与午餐点", "split"),
    "route": ("交接顺序", "比较准时与延误", "path"),
    "swap": ("换房评估", "复核前一节转场", "swap"),
    "pairs": ("配对复盘", "对照主点与邻点", "plot"),
}
MODELS = {
    "clubs": ("社团名额", "优先让更多人获得可接受的活动，再提高第一志愿满足率。", "users"),
    "exams": ("考试排考", "按共同考生和实际时间核查冲突，保留固定考试安排。", "book"),
    "volunteers": ("志愿者排班", "结合培训、意愿与休息要求，比较空岗和个人负担。", "clock"),
    "courts": ("场馆预约", "整场与三片球场共用资源，比较先到先得与轮换分配。", "court"),
}
LIMITS = {"minimum_pairs": "至少配对数", "improvement": "最小中位改善（秒）", "neighbor": "邻点增加（秒）",
          "last": "末班推迟（秒）", "late": "迟到增加（班）", "work": "负担增加（分钟）"}
METRICS = {
    "crossings": "午餐穿越人数", "counterflow": "对冲潜力", "left_to_right": "左向右", "right_to_left": "右向左",
    "stationary": "原地用餐", "same_side": "同侧移动", "unknown": "路线未知",
    "student_moves": "上个课间学生换房", "teacher_moves": "上个课间教师换房",
    "student_unknown": "第三节学生起点未知", "teacher_unknown": "第三节教师起点未知",
    "floor_changes": "上个课间师生换层", "building_changes": "上个课间师生跨楼", "floor_unknown": "上个课间楼层待核",
    "lunch_floor_changes": "午餐换层", "lunch_building_changes": "午餐跨楼", "lunch_floor_unknown": "午餐楼层待核",
    "room_cost": "两间教室代价",
}


@lab.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@lab.get("")
def home():
    return render_template("lab/home.html", pilot=PILOT, models=MODELS)


@lab.get("/brief")
def brief():
    return render_template("lab/brief.html")


@lab.get("/log")
def log():
    return send_file(ROOT / "WFLA_Corridor_Log.html", as_attachment=request.args.get("download") == "1")


@lab.get("/samples/<name>.csv")
def sample(name):
    if name not in ("timetable", "lunch", "zones", "classes", "students", "overrides"):
        abort(404)
    return send_file(ROOT / "bridge" / "synthetic" / (name + ".csv"), as_attachment=True)


def _read(key):
    file = request.files.get(key)
    return read_csv(file.read()) if file and file.filename else None


def _demo(name):
    return read_csv((ROOT / "bridge" / "synthetic" / (name + ".csv")).read_bytes())


def _source(run_id):
    store = current_app.extensions["store"]
    run = store.run(run_id)
    if not run or run["state"] not in ("OPTIMAL", "FEASIBLE"):
        raise ValueError("请先生成可行课表")
    data = store.get(run["dataset_id"])
    result = run["result"]
    if audit(data, result, result.get("locks", [])):
        raise ValueError("此课表未通过独立审计，请在排课页检查")
    return data, result


def _bridge(kind, ctx):
    from .room_swap import compare_swap, swap_example, eligible_lesson_ids
    store = current_app.extensions["store"]
    ctx["runs"] = [r for r in store.list_runs() if r["state"] in ("OPTIMAL", "FEASIBLE")]
    rid = request.args.get("run", type=int)
    ctx.update(run_id=rid, candidates=[], demo=not rid and request.method == "GET")
    if "run" in request.args and (not rid or not 0 < rid < 2**63):
        raise ValueError("方案编号必须是有效的正整数")
    data = None
    if rid:
        data, result = _source(rid)
        rows = timetable_rows(data, result)
        if kind == "swap":
            allowed = eligible_lesson_ids(data, result)
            ctx["candidates"] = [r for r in rows if r["课次"] in allowed and r["课型"] == "理论/艺术"]
    if ctx["demo"]:
        if kind == "swap":
            return compare_swap(*swap_example())
        return analyze(_demo("timetable"), _demo("lunch"), _demo("zones"))
    if not rid and kind == "swap":
        raise ValueError("请先选择课表")
    if not rid:
        rows = _read("timetable")
        if not rows:
            raise ValueError("请导入课次明细 CSV 或选择一份已生成课表")
    if rid and request.method == "GET":
        return analyze(rows) if kind == "od" else None
    classes, lunch, zones = _read("classes"), _read("lunch"), _read("zones")
    roster = data["students"] if rid else _read("students")
    if not rid and roster and not classes:
        raise ValueError("使用学生表时请同时提供班级午餐表")
    if classes:
        if not roster:
            raise ValueError("班级午餐表需搭配学生表或本机课表")
        lunch = resolve_lunch(roster, classes, lunch)
    if zones and not lunch:
        raise ValueError("分区核对需要午餐点，请先添加午餐表")
    if kind == "od":
        return analyze(rows, lunch, zones)
    if not lunch or not zones:
        raise ValueError("换房比较需要午餐点和经确认的观察线分区")
    return compare_swap(data, result, {"lessons": request.form.getlist("lesson"),
                                       "destinations": lunch, "zones": zones})


def _pairs(ctx):
    if ctx["demo"]:
        # Synthetic example only supplies the reported effects. No inferred side data.
        return pairs.evaluate(pairs.example_days())
    logs = [pairs.read_log(f.read()) for f in request.files.getlist("logs") if f.filename]
    limits = None
    if any(request.form.get(k) for k in LIMITS):
        limits = {}
        for k, label in LIMITS.items():
            val = request.form.get(k, "")
            if not val.isascii() or not val.isdigit() or len(val) > 5:
                raise ValueError("请完整填写六项预设值或全部留空，请检查" + label)
            limits[k] = int(val)
        if not 1 <= limits["minimum_pairs"] or not 1 <= limits["improvement"] <= 420:
            raise ValueError("最少配对数须为正数，最小改善须在 1 到 420 秒内")
    ctx["demo"] = bool(logs and logs[0]["source"] == "synthetic")
    return pairs.evaluate(logs, limits)


def _model(kind, ctx):
    import allocations
    sample = replay.example() if kind == "route" else allocations.example(kind)
    ctx["payload"] = json.dumps(sample, indent=2, ensure_ascii=False)
    if request.method == "POST":
        file = request.files.get("case")
        ctx["payload"] = file.read().decode("utf-8-sig") if file and file.filename else request.form.get("payload", "")
        data = json.loads(ctx["payload"], object_pairs_hook=_distinct, parse_constant=_reject,
                          parse_float=_finite)
        ctx["demo"] = data == sample
    else:
        data = sample
    if kind == "route":
        out = replay.replay(data)
        count = max(len(s["weights"]) for s in data["stops"].values())
        ctx["weights"] = [{"交接点": k, "最早开始": v["earliest"], "最晚完成": v["latest"], "交接用时": v["service"],
                           **{f"{data['weight_start'] + i * 30:+d} s": v["weights"][i] if i < len(v["weights"]) else None
                              for i in range(count)}}
                          for k, v in data["stops"].items()]
        return out
    return allocations.solve(kind, data)


def _reject(value):
    raise ValueError("请检查无效数值 " + value[:30])


def _finite(value):
    result = float(value)
    return result if math.isfinite(result) else _reject(value)


def _distinct(keys):
    obj = dict(keys)
    if len(obj) != len(keys):
        raise ValueError("JSON 中出现重复字段，请检查编号和权重")
    return obj


@lab.route("/<kind>", methods=["GET", "POST"])
def tool(kind):
    if kind not in (PILOT | MODELS):
        abort(404)
    ctx = dict(kind=kind, models=MODELS, pilot=PILOT, meta=(PILOT | MODELS)[kind], demo=request.method == "GET",
               limits=LIMITS, metrics=METRICS, output=None, error=None)
    try:
        if kind in ("od", "swap"):
            ctx["output"] = _bridge(kind, ctx)
        elif kind == "pairs":
            ctx["output"] = _pairs(ctx)
        else:
            ctx["output"] = _model(kind, ctx)
    except json.JSONDecodeError as exc:
        ctx["error"] = f"JSON 第 {exc.lineno} 行、第 {exc.colno} 列格式错误"
    except UnicodeError:
        ctx["error"] = "请用 UTF-8 编码重新保存输入文件"
    except (ValueError, csv.Error, RecursionError, OverflowError) as exc:
        ctx["error"] = str(exc)[:260]
    if ctx["output"]:
        ctx["output"]["source"] = "synthetic" if ctx["demo"] else "local"
        ctx["output"]["module"] = kind
        if ctx.get("run_id"):
            ctx["output"]["run_id"] = ctx["run_id"]
    return render_template("lab/tool.html", **ctx), 422 if ctx["error"] else 200
