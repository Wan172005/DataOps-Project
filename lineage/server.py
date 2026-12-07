"""HTTP server for the Interactive Data Lineage Explorer (port 8082)."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading

from build_lineage import build_lineage_data

PORT = int(os.getenv("LINEAGE_PORT", "8082"))
STATIC_INDEX = Path(__file__).parent / "static" / "index.html"


class LineageStore:
    def __init__(self):
        self.lock = threading.Lock()
        self.cached = None
        self.last_error = None

    def reload(self):
        try:
            data = build_lineage_data()
            with self.lock:
                self.cached = data
                self.last_error = None
            return data, None
        except Exception as exc:
            with self.lock:
                self.last_error = str(exc)
            return None, str(exc)

    def get(self):
        with self.lock:
            if self.cached is not None:
                return self.cached, None
        return self.reload()


def make_handler(store):
    class LineageHandler(BaseHTTPRequestHandler):
        def _send_json(self, code, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body = STATIC_INDEX.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/lineage":
                data, err = store.get()
                if err:
                    self._send_json(503, {"error": err})
                else:
                    self._send_json(200, data)
            elif self.path == "/health":
                self._send_json(200, {"status": "ok"})
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/api/reload":
                data, err = store.reload()
                if err:
                    self._send_json(503, {"error": err})
                else:
                    self._send_json(200, data)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            return

    return LineageHandler


def main():
    store = LineageStore()
    store.reload()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), make_handler(store))
    print(f"[lineage-viewer] Listening on http://0.0.0.0:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
