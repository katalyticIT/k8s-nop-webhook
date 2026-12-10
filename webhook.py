
# webhook.py - no-operation k8s admission webhook

# * Uses only standard Python modules (http.server, socketserver, json, datetime)
# * compatible with all RHEL Python versions (Python 3.6 and later).
# * The server
#   - listens locally on 127.0.0.1:8080,
#   - returns a 405 status code for non-POST requests,
#   - returns a 404 status code for other addresses than /validate & /mutate
#   - and always returns the `request.uid` with `“allowed”: true`.

import datetime
import json
import os
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

CONFIG_FILE = "/app/config.json"


def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


CONFIG = load_config()
CERT_PATH = CONFIG.get("cert_path", "/etc/ktailor/certs")
DUMP_REQS = bool(CONFIG.get("dump_reqs", False))


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class NopWebhookHandler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        # log in _send_response with exact Byte-Length
        pass

    def _access_log(self, code, size):
        ts = datetime.datetime.now(datetime.timezone.utc).strftime("%d/%b/%Y:%H:%M:%S +0000")
        ua = self.headers.get("User-Agent", "-")
        print(
            f'{self.client_address[0]} - - [{ts}] "{self.requestline}" {code} {size} "-" "{ua}"',
            flush=True,
        )

    def _send_response(self, code, content_type, body_bytes):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)
        self._access_log(code, len(body_bytes))

    def _send_text(self, code, message):
        self._send_response(code, "text/plain", (message + "\n").encode("utf-8"))

    def do_GET(self):
        if self.path == "/healthz":
            self._send_text(200, "ok")
            return

        if self.path in ("/mutate", "/validate"):
            self._send_text(405, "method not allowed")
            return

        self._send_text(404, "not found")

    def do_POST(self):
        if self.path not in ("/mutate", "/validate"):
            self._send_text(404, "not found")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_text(400, "empty request body")
            return

        raw_body = self.rfile.read(content_length)

        try:
            review = json.loads(raw_body.decode("utf-8"))
        except Exception:
            if DUMP_REQS:
                one_line = " ".join(raw_body.decode("utf-8", errors="replace").splitlines())
                print(f"DUMP_REQ {self.path} (invalid json): {one_line}", flush=True)
            self._send_text(400, "could not decode body")
            return

        if DUMP_REQS:
            one_line_json = json.dumps(review, separators=(",", ":"))
            print(f"DUMP_REQ {self.path}: {one_line_json}", flush=True)

        uid = review.get("request", {}).get("uid")
        if not uid:
            self._send_text(400, "missing admission review request or uid")
            return

        response_obj = {
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": {
                "uid": uid,
                "allowed": True,
            },
        }
        resp_bytes = json.dumps(response_obj).encode("utf-8")
        self._send_response(200, "application/json", resp_bytes)


if __name__ == "__main__":
    cert_file = os.path.join(CERT_PATH, "tls.crt")
    key_file = os.path.join(CERT_PATH, "tls.key")
    port = int(os.environ.get("PORT", "8443"))

    server = ThreadedHTTPServer(("0.0.0.0", port), NopWebhookHandler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    if hasattr(ssl, "TLSVersion"):
        context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=cert_file, keyfile=key_file)

    server.socket = context.wrap_socket(server.socket, server_side=True)

    print(
        f"k8s-nop-webhook listening on :{port} (cert_path={CERT_PATH}, dump_reqs={DUMP_REQS})",
        flush=True,
    )
    server.serve_forever()
