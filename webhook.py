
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
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


def log(level, message):
    ts = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    print(f"{ts} {level} k8s-nop-webhook: {message}", flush=True)


class NopWebhookHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # suppress standard access log of Python (NGINX is already logging)
        pass

    # send response text
    def _send_text(self, code, message):
        body = (message + "\n").encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # decline incoming GET request
    def do_GET(self):
        log("WARN", f"Rejected GET request to {self.path}")
        self._send_text(405, "method not allowed")

    # handle incoming POST request
    def do_POST(self):

        # operate as Validating OR Mutating Adm. Webhook
        if self.path not in ("/mutate", "/validate"):
            self._send_text(404, "not found")
            return

        # check length of request body (if any)
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_text(400, "empty request body")
            return

        # handle request body
        try:
            raw_body = self.rfile.read(content_length)
            review = json.loads(raw_body.decode("utf-8"))
            uid = review.get("request", {}).get("uid")
            if not uid:
                self._send_text(400, "missing admission review request or uid")
                return
        except Exception as e:
            log("ERROR", f"Could not decode body: {e}")
            self._send_text(400, "could not decode body")
            return

        log("INFO", f"{self.path}: no change (uid={uid})")

        # build response incl. uid sent by kubernetes in request
        response_obj = {
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": {
                "uid": uid,
                "allowed": True,
            },
        }
        resp_bytes = json.dumps(response_obj).encode("utf-8")

        # send response ("Pass")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp_bytes)))
        self.end_headers()
        self.wfile.write(resp_bytes)


# run on localhost:8080
if __name__ == "__main__":
    server = ThreadedHTTPServer(("127.0.0.1", 8080), NopWebhookHandler)
    log("INFO", "Python backend listening on 127.0.0.1:8080")
    server.serve_forever()

