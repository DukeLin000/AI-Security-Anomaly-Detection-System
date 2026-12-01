"""Local-only, authenticated snapshot Log Server. No production deployment."""
import argparse
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
from src.log_protocol import HOST, PORT, PATH, MAX_BYTES, TIMEOUT, get_token, encode_snapshot, validate_snapshot
from src.raw_logs import generate_raw

class LogServer(HTTPServer):
    def __init__(self, address, token, payload):
        self.token = token
        self.payload = payload
        super().__init__(address, LogHandler)

class LogHandler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(TIMEOUT)
        super().setup()

    def version_string(self):
        return "LocalLogPOC"

    def log_message(self, format, *args):
        # Do not log credentials, URL parameters or payloads.
        pass

    def respond(self, status, body=b""):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        if body:
            self.wfile.write(body)
        self.close_connection = True

    def authorized(self):
        expected_host = f"{HOST}:{self.server.server_port}"
        if self.headers.get_all("Host") != [expected_host]:
            self.respond(400)
            return False
        supplied = self.headers.get_all("Authorization") or []
        expected = ("Bearer " + self.server.token).encode("ascii")
        if len(supplied) != 1 or not hmac.compare_digest(supplied[0].encode("utf-8"), expected):
            self.respond(401)
            return False
        if self.path != PATH:
            self.respond(404)
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Length"):
            self.respond(400)
            return
        self.respond(200, self.server.payload)

    def do_PUT(self):
        if not self.authorized():
            return
        lengths = self.headers.get_all("Content-Length") or []
        if (self.headers.get_all("Transfer-Encoding") or len(lengths) != 1
                or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 8):
            self.respond(400)
            return
        size = int(lengths[0])
        if not 1 <= size <= MAX_BYTES:
            self.respond(413)
            return
        types = self.headers.get_all("Content-Type") or []
        if len(types) != 1 or types[0].split(";")[0].strip().lower() != "application/json":
            self.respond(415)
            return
        try:
            payload = self.rfile.read(size)
            if len(payload) != size:
                raise ValueError("Incomplete body")
            validate_snapshot(payload)
        except (ValueError, TypeError, OverflowError, OSError):
            self.respond(400)
            return
        # Replace only after complete validation. Identical PUT is idempotent.
        self.server.payload = payload
        self.respond(204)

def main():
    parser = argparse.ArgumentParser(description="Local synthetic Log Server")
    parser.add_argument("--windows", type=int, default=1000)
    args = parser.parse_args()
    try:
        token = get_token()
        payload = encode_snapshot(generate_raw(args.windows, seed=43))
    except ValueError as exc:
        parser.error(str(exc))
    with LogServer((HOST, PORT), token, payload) as server:
        print(f"Local Log Server ready: http://{HOST}:{PORT}{PATH} (synthetic snapshot)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
