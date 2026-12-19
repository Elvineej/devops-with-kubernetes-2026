"""Small external Generic webhook receiver for the course broadcaster.

Cloud Run stores each accepted message in its own application logs, making
end-to-end delivery independently verifiable outside the Kubernetes cluster.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/healthz":
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def do_POST(self):
        token = os.environ.get("WEBHOOK_TOKEN", "")
        if not token or self.path != f"/hook/{token}":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > 4096:
                raise ValueError("invalid payload length")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
                raise ValueError("message is required")
        except (ValueError, json.JSONDecodeError):
            self.send_error(400)
            return
        print(f"WEBHOOK received: {payload['message']}", flush=True)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
