import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/pingpong':
            self.send_error(404)
            return
        with self.server.counter_lock:
            body = f'pong {self.server.counter}'.encode('utf-8')
            self.server.counter += 1
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class PingPongServer(ThreadingHTTPServer):
    def __init__(self, address):
        super().__init__(address, Handler)
        self.counter = 0
        self.counter_lock = Lock()


def main():
    port = int(os.environ.get('PORT', '3000'))
    with PingPongServer(('0.0.0.0', port)) as server:
        server.serve_forever()


if __name__ == '__main__':
    main()
