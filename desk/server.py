"""The Approval Desk web server. Run it from the repository folder:

    python -m desk.server

Then open http://127.0.0.1:8000 in your browser. It uses only Python's own
tools, so nothing needs installing, and it listens on this computer only.
"""

import json
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import ObedientModel, Request, crm, handle

from .approver import DeskApprover
from .report import build_report

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 20_000  # bytes a browser may send in one request


class Desk:
    """Everything the server shares: the approver and the jobs people started."""

    def __init__(self, timeout=300):
        self.approver = DeskApprover(timeout)
        self.jobs = []
        self._lock = threading.Lock()

    def start(self, message, customer_id):
        """Start one job in the background and return its id."""
        with self._lock:
            job = {"id": len(self.jobs) + 1, "message": message, "customer_id": customer_id, "status": "running"}
            self.jobs.append(job)
        threading.Thread(target=self._run, args=(job,), daemon=True).start()
        return job["id"]

    def _run(self, job):
        request = Request(message=job["message"], customer_id=job["customer_id"])
        result = handle(request, ObedientModel(), self.approver)
        job["result"] = asdict(result)
        job["status"] = "done"

    def state(self):
        with self._lock:
            jobs = [dict(job) for job in self.jobs]
        return {"approvals": self.approver.items(), "jobs": jobs, "customers": sorted(crm.ACCOUNTS)}


def make_handler(desk):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/api/state":
                self._send(200, desk.state())
            elif self.path == "/api/report":
                data = build_report(desk.state()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="approval-desk-audit-report.md"')
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            elif self.path == "/" and PAGE.exists():
                self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/":
                self._send(200, b"Approval Desk is running. The page comes in step 3. See /api/state.", "text/plain")
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            # Only JSON from our own page. A web page on another site cannot send this without asking first.
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self._send(415, {"error": "send JSON"})
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._send(413, {"error": "too big"})
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "bad JSON"})
            if not isinstance(body, dict):
                return self._send(400, {"error": "bad JSON"})

            if self.path == "/api/send":
                message = body.get("message")
                customer_id = body.get("customer_id") or None
                if not isinstance(message, str) or not message.strip():
                    return self._send(400, {"error": "write a message"})
                if customer_id is not None and customer_id not in crm.ACCOUNTS:
                    return self._send(400, {"error": "unknown customer"})
                self._send(200, {"job": desk.start(message, customer_id)})
            elif self.path == "/api/decide":
                ok = desk.approver.decide(body.get("id"), body.get("approve") is True)
                self._send(200 if ok else 404, {"ok": ok})
            else:
                self._send(404, {"error": "not found"})

        def log_message(self, *args):
            pass  # keep the terminal quiet

    return Handler


def make_server(desk, port=8000):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(desk))


if __name__ == "__main__":
    server = make_server(Desk())
    print("Approval Desk: open http://127.0.0.1:8000  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
