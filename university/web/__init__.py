"""Single-computer, ephemeral university scheduler. No administrative data store."""
from __future__ import annotations
from dataclasses import dataclass,field
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
from ipaddress import ip_address
from pathlib import Path
from secrets import token_urlsafe,compare_digest
from threading import Lock
from time import monotonic
from zipfile import BadZipFile

from flask import Flask,request,session,jsonify,render_template,send_file,g
from werkzeug.exceptions import HTTPException
from ..exchange import read_json
from ..exchange.workbook import MAX_BYTES
from ..campus.schema import Invalid
from . import service
from .projection import board,research
from .exports import download,MIMES,NAMES

INITIAL=dict(kind="published",key="rice.edu",case="base",method="balanced-1-1")


@dataclass
class Desk:
    token:str=field(default_factory=lambda:token_urlsafe(32))
    version:int=0
    used:float=field(default_factory=monotonic)
    state:dict|None=None
    lock:Lock=field(default_factory=Lock)


def create_app():
    app=Flask(__name__)
    app.config.update(SECRET_KEY=token_urlsafe(40),SESSION_COOKIE_NAME="wfla_desk",SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict",TRUSTED_HOSTS=["127.0.0.1","localhost","[::1]"],
                      MAX_CONTENT_LENGTH=MAX_BYTES,MAX_WORKSPACES=6,IDLE_SECONDS=3600)
    app.json.ensure_ascii=False
    desks={}
    guard=Lock()
    running=Lock()

    def failure(text,status):
        return jsonify(error=text),status

    @app.before_request
    def local():
        if not request.remote_addr or not ip_address(request.remote_addr).is_loopback:
            return failure("仅供本机访问",403)
        host=request.host_url.rstrip("/")
        if (request.headers.get("Origin",host)!=host or
                request.headers.get("Sec-Fetch-Site","none") not in ("same-origin","none")):
            return failure("请从本机工作台打开",403)
        if request.endpoint in ("static","health","showcase"):
            return
        with guard:
            now=monotonic()
            expired=[k for k,v in desks.items() if not v.lock.locked() and now-v.used>app.config["IDLE_SECONDS"]]
            for k in expired:
                del desks[k]
            sid=session.get("workspace")
            if sid not in desks:
                if request.endpoint!="home":
                    return failure("本机会话已过期，请刷新页面",401)
                if len(desks)>=app.config["MAX_WORKSPACES"]:
                    return failure("本机工作区已满，请在未使用的窗口中清空工作区",429)
                sid=token_urlsafe(24)
                session["workspace"]=sid
                desks[sid]=Desk()
            g.desk=desks[sid]
            g.desk.used=now
        key=request.headers.get("X-WFLA-Desk","")
        if request.endpoint not in ("home","export") and (not key.isascii() or not compare_digest(key,g.desk.token)):
            return failure("页面凭据已失效，请刷新页面",403)

    @app.after_request
    def private(response):
        response.headers.update({"Cache-Control":"private, no-store","Referrer-Policy":"no-referrer",
            "X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY",
            "Cross-Origin-Resource-Policy":"same-origin"})
        if request.endpoint!="showcase" or response.status_code!=200:
            response.headers["Content-Security-Policy"]=(
                "default-src 'self'; object-src 'none'; base-uri 'none'; "
                "script-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        return response

    @app.errorhandler(HTTPException)
    def http_error(err):
        return failure("文件超过 48 MiB" if err.code==413 else "该请求不可用",err.code)

    @app.errorhandler(Exception)
    def handle(err):
        if isinstance(err,Invalid):
            return failure(str(err)[:500],422)
        if isinstance(err,(KeyError,ValueError,TypeError,BadZipFile,IndexError,AttributeError,RecursionError)):
            return failure("请核对文件格式、字段和选择，原有数据未改变",422)
        if app.testing:
            raise err
        # Avoid putting raw local intake, forms or personal identifiers in server logs.
        return failure("运行失败，未替换原有数据。请核对本机资源和输入文件。",500)

    @app.get("/health")
    def health():
        return jsonify(service="wfla-university",version=1,local_only=True)

    @app.get("/")
    def home():
        return render_template("index.html",token=g.desk.token)

    @app.get("/showcase",provide_automatic_options=False)
    def showcase():
        """Serve only the self-contained public study, outside workspace/session handling."""
        if request.query_string:
            return failure("展示页不接受参数",400)
        target=Path(__file__).resolve().parents[2]/"showcase"/"index.html"
        if not target.is_file():
            return failure("未找到公开展示页，请检查项目文件",404)
        # Normalize CRLF just as the HTML parser does. Only the single compiled
        # study script may execute. The page also enforces its own digest.
        page=target.read_text(encoding="utf-8")
        if page.count("<script>")!=1 or "</script>" not in page.partition("<script>")[2]:
            return failure("公开展示页格式有误",503)
        inline=page.partition("<script>")[2].partition("</script>")[0]
        digest=b64encode(sha256(inline.encode("utf-8")).digest()).decode("ascii")
        response=app.response_class(page,mimetype="text/html")
        response.headers["Content-Security-Policy"]=(
            "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; "
            "img-src data:; style-src 'unsafe-inline'; script-src 'sha256-"+digest+"'; "
            "sandbox allow-scripts allow-downloads allow-popups allow-popups-to-escape-sandbox")
        return response

    @app.get("/api/catalog")
    def catalog():
        return jsonify(service.catalog())

    @app.get("/api/research")
    def evidence():
        if request.args:
            if list(request.args.lists())!=[("view",["summary"])]:
                return failure("未知的证据视图",422)
            from .run_browser import overview
            return jsonify(overview())
        return jsonify(research())

    @app.get("/api/public-runs")
    def public_runs():
        from .run_browser import page
        fields={"school","version","q","outcome","p"}
        if ("school" not in request.args or not request.args.keys()<=fields
                or any(len(v)!=1 for _,v in request.args.lists())):
            return failure("请检查学校、筛选项和页码",422)
        try:
            result=page(**request.args.to_dict())
        except ValueError:
            return failure("该院校、条件或页码无效",422)
        return jsonify(result)

    @app.get("/api/economics")
    def economics():
        from .economics import project
        if any(k not in ("tag","ccn","target") or len(request.args.getlist(k))!=1 for k in request.args):
            return failure("请使用情景、讨论班和目标选择器",422)
        target=request.args.get("target","95")
        if target not in ("95","100"):
            return failure("未知恢复目标",422)
        return jsonify(project(request.args.get("tag","econ-050-walk00-isolate"),
                               request.args.get("ccn","21857"),int(target)))

    def send(desk,model,replace=True):
        response=jsonify(version=desk.version+int(replace),view=board(model))
        if replace:
            desk.state=model
            desk.version+=1
        return response

    @app.get("/api/state")
    def current():
        desk=g.desk
        with desk.lock:
            return send(desk,desk.state or service.select_builtin(INITIAL),desk.state is None)

    @app.post("/api/<operation>")
    def act(operation):
        desk=g.desk
        if not desk.lock.acquire(blocking=False):
            return failure("此工作区正在运算，请稍后重试",409)
        try:
            if request.headers.get("If-Match")!=str(desk.version):
                return failure("课表版本有变化，请刷新后核对再操作",409)
            if operation=="clear":
                with guard:
                    desks.pop(session["workspace"],None)
                    session.clear()
                return jsonify(cleared=True)
            if not running.acquire(blocking=False):
                return failure("另一工作区正在处理，请稍后重试",409)
            try:
                state=desk.state
                if operation=="import":
                    return send(desk,service.upload(request.get_data(cache=False)))
                if not request.is_json:
                    return failure("此操作需要 JSON",415)
                data=read_json(request.get_data(cache=False))
                if not isinstance(data,dict):
                    return failure("请输入参数对象",422)
                if operation=="demo":
                    return send(desk,service.select_builtin(data))
                if not state:
                    return failure("请先打开工作区",409)
                if operation in ("audit","activate") and "raw_table" in data:
                    if not isinstance(data["raw_table"],str) or "table" in data:
                        return failure("请只提供一份待核验的课表",422)
                    plan=read_json(data["raw_table"])
                    if not isinstance(plan,dict):
                        return failure("待核验的课表必须是 JSON 对象",422)
                    data={"table":plan}
                if operation=="audit":
                    return jsonify(service.diagnosis(state,data.get("table")))
                if operation=="person":
                    return jsonify(service.person_details(state,data))
                if operation=="activate":
                    return send(desk,service.installed_plan(state,data["table"]))
                if operation=="previous":
                    return send(desk,service.previous(state))
                action={"solve":service.optimize,"incident":service.disrupt,
                        "switch":service.switch,"restore":service.restore}.get(operation)
                if action:
                    return send(desk,action(state,data))
                return failure("未知操作",404)
            finally:
                running.release()
        finally:
            desk.used=monotonic()
            desk.lock.release()

    @app.get("/export/<name>")
    def export(name):
        if name not in NAMES:
            return failure("未知格式",404)
        desk=g.desk
        with desk.lock:
            if not desk.state or request.args.get("version")!=str(desk.version):
                return failure("当前课表已改变，请刷新后导出",409)
            data=download(desk.state,name)
        return send_file(BytesIO(data),mimetype=MIMES[name.rsplit(".",1)[1]],as_attachment=True,
                         download_name=name,conditional=False,etag=False)

    return app
