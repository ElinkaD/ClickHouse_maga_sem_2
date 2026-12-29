"""JSON HTTP router for the lab service."""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import handlers
from .clickhouse import ClickHouse
from .config import setting


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.dispatch("GET")

    def reply(self, status: int, value: dict | None = None) -> None:
        body = b"" if value is None else json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        if value is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def dispatch(self, method: str) -> None:
        url = urlsplit(self.path)
        path = url.path
        params = parse_qs(url.query, keep_blank_values=True)
        if method == "GET" and path == "/ping":
            self.reply(200)
            return

        try:
            db = ClickHouse()
            reading = re.fullmatch(r"/realty/(\d+)/readings", path)
            payment = re.fullmatch(r"/realty/(\d+)/payments", path)
            if reading and method == "GET":
                result = handlers.get_readings(db, int(reading[1]), params)
            elif payment and method == "GET":
                result = handlers.get_payments(db, int(payment[1]), params)
            else:
                result = (404, {"message": "Not found"})
            self.reply(*result)
        except ValueError as exc:
            self.reply(400, {"message": str(exc)})
        except (OSError, RuntimeError) as exc:
            self.log_error("Backend error: %s", exc)
            self.reply(500, {"message": "Internal server error"})


def main() -> None:
    port = int(setting("APP_PORT"))
    server = ThreadingHTTPServer(("0.0.0.0", port), RequestHandler)
    print(f"Energosbyt API listening on {port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
