from http.server import BaseHTTPRequestHandler, HTTPServer
import json

HANDLES = {}
REVOKED = False

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        global REVOKED
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""
        if self.path == "/tasks":
            handle = "test-handle-456"
            HANDLES[handle] = True
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"taskId": handle}).encode())
        elif self.path == "/oauth/revoke":
            REVOKED = True
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"revoked": true}')
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path.startswith("/tasks/"):
            handle = self.path.split("/")[-1]
            if handle in HANDLES and not REVOKED:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "valid"}).encode())
                return
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error": "revoked"}')
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    print("negative fixture on http://127.0.0.1:8766")
    HTTPServer(("127.0.0.1", 8766), Handler).serve_forever()
