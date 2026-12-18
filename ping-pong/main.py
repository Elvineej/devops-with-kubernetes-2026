"""Ping-pong application: counts requests and persists the total into a shared volume."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

PINGS_FILE = Path(os.environ.get('PINGS_FILE', '/data/pings.txt'))


def read_count(pings_file):
    try:
        content = pings_file.read_text(encoding='utf-8').strip()
    except OSError:
        return 0
    try:
        return max(int(content), 0)
    except ValueError:
        return 0


def write_count(pings_file, count):
    pings_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = pings_file.with_name(pings_file.name + '.tmp')
    temporary.write_text(f'{count}\n', encoding='utf-8')
    os.replace(temporary, pings_file)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/pingpong':
            self.send_error(404)
            return
        with self.server.counter_lock:
            current = self.server.counter
            self.server.counter = current + 1
            write_count(self.server.pings_file, self.server.counter)
        body = f'pong {current}'.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print('%s - %s' % (self.address_string(), format % args), flush=True)


class PingPongServer(ThreadingHTTPServer):
    def __init__(self, address, pings_file=None):
        super().__init__(address, Handler)
        self.pings_file = PINGS_FILE if pings_file is None else pings_file
        self.counter = read_count(self.pings_file)
        self.counter_lock = Lock()


def main():
    port = int(os.environ.get('PORT', '3000'))
    with PingPongServer(('0.0.0.0', port)) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        print(f'Restored ping counter: {server.counter}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
