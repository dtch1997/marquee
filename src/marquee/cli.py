"""`marquee <dir>` — serve a directory behind a public tunnel and print the URL,
holding it open until Ctrl-C."""
from __future__ import annotations
import argparse
import time

from marquee.core import PROVIDERS, serve


def main(argv=None):
    ap = argparse.ArgumentParser(prog="marquee",
                                 description="Serve a directory behind a public tunnel.")
    ap.add_argument("directory", help="directory to serve")
    ap.add_argument("-p", "--provider", default="cloudflare",
                    help=f"tunnel provider ({', '.join(sorted(PROVIDERS))})")
    ap.add_argument("-e", "--entry", default="status.html",
                    help="file within the directory to link (\"\" for the root)")
    ap.add_argument("--port", type=int, default=None, help="local port (default: a free one)")
    ap.add_argument("--wait", type=float, default=40.0, help="seconds to wait for the URL")
    args = ap.parse_args(argv)

    url, stop = serve(args.directory, entry=args.entry, port=args.port,
                      provider=args.provider, wait=args.wait)
    print(url, flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
