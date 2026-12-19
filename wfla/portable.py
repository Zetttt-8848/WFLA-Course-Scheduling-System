"""Transient four-CSV repair workflow. No connection to the school database."""
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from flask import Blueprint, render_template, request, send_file

from repair import solve
from repair.__main__ import EXAMPLE, SUCCESS, _fingerprint, _review
from repair.csv_io import load_csv, write_changes


portable = Blueprint("portable", __name__, url_prefix="/lab/portable")
TABLES = {"calendar": "日历与休息边界", "rooms": "教室与容量",
          "events": "原课表与可选范围", "availability": "禁排与临时停用"}
STATUS = {"OPTIMAL": "已证最优", "FEASIBLE": "可行，未证最优",
          "UNKNOWN": "未确定", "INFEASIBLE": "当前条件下无解"}


@portable.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@portable.get("/template.zip")
def template():
    payload = BytesIO()
    with ZipFile(payload, "w", compression=ZIP_DEFLATED) as archive:
        for key in TABLES:
            path = EXAMPLE / (key + ".csv")
            if not path.is_file() or path.is_symlink():
                raise FileNotFoundError("缺少样表")
            archive.writestr(path.name, path.read_bytes())
    payload.seek(0)
    return send_file(payload, as_attachment=True, download_name="repair-example.zip",
                     mimetype="application/zip")


def _calculate(demo):
    with TemporaryDirectory(prefix="wfla-portable-") as folder:
        work = Path(folder)
        if demo:
            if request.files:
                raise ValueError("演示不读取外部文件，请选择四表试排。")
            problem = load_csv(EXAMPLE)
        else:
            if set(request.files) != set(TABLES) or any(len(request.files.getlist(k)) != 1 for k in TABLES):
                raise ValueError("请分别选择日历、教室、课次与可用时间四张 CSV 表，每项一份。")
            # Only the field names above determine local paths. Ignore every client filename.
            for key in TABLES:
                request.files[key].save(work / (key + ".csv"))
            problem = load_csv(work)
        direct = solve(problem, direct=True)
        report = solve(problem)
        report.update(direct=direct, input_sha256=_fingerprint(problem))
        _review(problem, report)
        output = dict(report=report, periods=problem["periods"], demo=demo,
                      count=len(problem["events"]), bans=len(problem["outages"]))
        if report["status"] in SUCCESS:
            changes = work / "changes.csv"
            write_changes(changes, problem, report)
            output["csv_blob"] = b64encode(changes.read_bytes()).decode("ascii")
            payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
            output["json_blob"] = b64encode(payload.encode("utf-8")).decode("ascii")
        return output


@portable.route("", methods=["GET", "POST"])
def page():
    context = dict(meta=("通用调课",), tables=TABLES, statuses=STATUS)
    if request.method == "POST":
        try:
            action = request.form.get("action")
            if action not in ("demo", "upload"):
                raise ValueError("请选择合成演示或上传四张表。")
            context.update(_calculate(action == "demo"))
        except UnicodeError:
            context["error"] = "请将四张表另存为 UTF-8 CSV。"
        except (ValueError, RuntimeError) as exc:
            context["error"] = str(exc)
        except OSError:
            context["error"] = "本机临时文件读写失败，请检查磁盘和目录权限。"
    return render_template("lab/portable.html", **context), 422 if "error" in context else 200
