"""A tiny local chat server: no dependencies, no API key, no network.

Run: python3 app/server.py  then open http://127.0.0.1:8000
"""
import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from answer import Assistant  # noqa: E402

ASSISTANT = Assistant()
PAGE = pathlib.Path(__file__).resolve().parent / "chat.html"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_text(encoding="utf-8"), "text/html; charset=utf-8")
        elif self.path == "/health":
            self._send(200, json.dumps({"ok": True, "chunks": len(ASSISTANT.index.chunks)}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/ask":
            self._send(404, json.dumps({"error": "not found"}))
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send(400, json.dumps({"error": "invalid json"}))
            return
        question = (payload.get("question") or "").strip()
        if not question:
            self._send(400, json.dumps({"error": "question is required"}))
            return
        self._send(200, json.dumps(ASSISTANT.ask(question), ensure_ascii=False))

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"listening on http://127.0.0.1:{port}  ({len(ASSISTANT.index.chunks)} passages indexed)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
