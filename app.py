import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from service import JobService

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/jobs":
            return self.reply(self.server.jobs.dashboard())
        files = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                 "/style.css": ("style.css", "text/css")}
        if self.path not in files:
            return self.send_error(404)
        name, mime = files[self.path]
        self.reply((ROOT / "static" / name).read_bytes(), mime)

    def mutate(self):
        if self.headers.get("Origin") != f"http://{HOST}:{self.server.server_port}":
            return self.send_error(403)
        match = re.fullmatch(r"/jobs/([0-9]{1,18})", self.path)
        if not (self.command == "POST" and self.path == "/jobs" or self.command != "POST" and match):
            return self.send_error(404)
        try:
            if self.command == "DELETE":
                self.server.jobs.delete(int(match[1]))
            else:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 65536:
                    raise ValueError("Invalid request size.")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected a job.")
                self.server.jobs.save(data, int(match[1]) if match else None)
            self.reply(self.server.jobs.dashboard())
        except ValueError as exc:
            self.reply({"error": str(exc)}, status=400)
        except LookupError:
            self.reply({"error": "Application no longer exists. Reload the page."}, status=404)

    do_POST = do_PUT = do_DELETE = mutate


if __name__ == "__main__":
    with HTTPServer((HOST, PORT), Handler) as server:
        server.jobs = JobService(ROOT / "jobs.sqlite3")
        print(f"Open http://{HOST}:{PORT}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.jobs.db.close()
