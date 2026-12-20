"""Local-only launch. python -m university.web --open"""
import argparse
import webbrowser

from waitress import create_server
from . import create_app


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port",default=5058,type=int)
    cli.add_argument("--open",action="store_true")
    args=cli.parse_args()
    if not 1<=args.port<=65535:
        cli.error("Choose a TCP port in 1..65535")
    server=create_server(create_app(),host="127.0.0.1",port=args.port,threads=4,channel_timeout=240,
                         max_request_body_size=48*1024**2,inbuf_overflow=49*1024**2)
    url=f"http://127.0.0.1:{args.port}/"
    print("WFLA University | local workspace",url,flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.run()
    finally:
        server.close()


if __name__=="__main__":
    main()
