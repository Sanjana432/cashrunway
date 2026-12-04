"""Run the CashRunway demo or write a reproducible report."""
import argparse
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .engine import simulate

STATIC = Path(__file__).with_name("static")
ASSETS = {
    "/": ("text/html", "index.html"),
    "/style.css": ("text/css", "style.css"),
    "/app.js": ("text/javascript", "app.js"),
}
SETTINGS = {"opening_minor", "extra_delay", "trials", "seed"}


class DemoHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, media, payload):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def json_reply(self, status, data):
        self.reply(status, "application/json", json.dumps(data, allow_nan=False).encode())

    def local(self):
        host = self.headers.get("Host", "").split(":")[0].lower()
        if host in {"localhost", "127.0.0.1"}:
            return True
        self.json_reply(403, {"error": "Open CashRunway on localhost."})
        return False

    def do_GET(self):
        if not self.local():
            return
        if self.path in ASSETS:
            media, name = ASSETS[self.path]
            self.reply(200, media, (STATIC / name).read_bytes())
        elif self.path == "/health":
            self.json_reply(200, {"status": "ok"})
        else:
            self.json_reply(404, {"error": "Page not found."})

    def do_POST(self):
        if not self.local():
            return
        if self.path != "/api/simulate":
            self.json_reply(404, {"error": "Page not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_reply(415, {"error": "Send application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 1024:
                self.json_reply(413, {"error": "Simulation settings must fit in 1 KiB."})
                return
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or not set(payload) <= SETTINGS:
                raise ValueError("Use supported simulation settings.")
            report = simulate(**payload)
        except (ValueError, RecursionError) as exc:
            self.json_reply(400, {"error": str(exc)})
        except TimeoutError:
            self.json_reply(408, {"error": "The request body took too long."})
        else:
            self.json_reply(200, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", default=8163, type=int)
    run = commands.add_parser("simulate")
    run.add_argument("--opening-cash", type=int, default=280000, help="Opening cash in whole rupees")
    run.add_argument("--extra-delay", type=int, default=7)
    run.add_argument("--trials", type=int, default=500)
    run.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.command == "simulate":
        try:
            report = simulate(args.opening_cash * 100, args.extra_delay, args.trials, args.seed)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(report, indent=2))
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), DemoHandler) as server:
        print(f"CashRunway is running at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
