from http.server import BaseHTTPRequestHandler, HTTPServer
import json

HANDLES = {}

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""
        if self.path == "/tasks":
            handle = "test-handle-123"
            HANDLES[handle] = True
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"taskId": handle}).encode())
        elif self.path == "/oauth/revoke":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"revoked": true}')
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path.startswith("/tasks/"):
            handle = self.path.split("/")[-1]
            if handle in HANDLES:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "still-valid"}).encode())
                return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    print("fixture listening on http://127.0.0.1:8765")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
