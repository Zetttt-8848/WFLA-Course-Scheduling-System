"""Run on the local machine only: python run.py [--open] [--port 5000]."""
import argparse
import multiprocessing


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=5000)
    parser.add_argument("--open",action="store_true",help="Open the local browser")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo",action="store_true",help="Use a separate local database for practice")
    mode.add_argument("--repair-demo",action="store_true",help="Start with an audited synthetic timetable in a separate database")
    args=parser.parse_args()
    from wfla.web import create_app
    from waitress import serve
    from pathlib import Path
    demo_db = Path(__file__).resolve().parent / "instance" / ("repair-demo.sqlite3" if args.repair_demo else "operations-demo.sqlite3")
    app = create_app(database=demo_db if args.demo or args.repair_demo else None)
    app.config["DEMO_DB"] = args.demo or args.repair_demo
    app.config["REPAIR_DEMO"] = args.repair_demo
    page = "/lab"
    if args.repair_demo:
        from wfla.repair_demo import fixture
        store = app.extensions["store"]
        if not store.list_runs():
            store.save_snapshot(*fixture())
        page = "/lab/repair?run=1"
    url = f"http://127.0.0.1:{args.port}{page}"
    print(f"WFLA local website: {url}",flush=True)
    if args.open:
        import threading,webbrowser
        threading.Timer(1.5,lambda:webbrowser.open(url)).start()
    serve(app,host="127.0.0.1",port=args.port,threads=4)


if __name__=="__main__":
    multiprocessing.freeze_support()
    main()
