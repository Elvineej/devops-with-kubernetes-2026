"""Ping-pong application: counts requests and stores the total in Postgres."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from store import MemoryCounterStore, PostgresCounterStore


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/pingpong':
            number = self.server.store.take_number()
            self.respond(200, f'pong {number}'.encode('utf-8'))
            return
        if self.path == '/pings':
            self.respond(200, str(self.server.store.count()).encode('utf-8'))
            return
        if self.path == '/healthz':
            self.respond(200, b'ok')
            return
        self.send_error(404)

    def respond(self, status, body):
        self.send_response(status)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print('%s - %s' % (self.address_string(), format % args), flush=True)


class PingPongServer(ThreadingHTTPServer):
    def __init__(self, address, store=None):
        super().__init__(address, Handler)
        self.store = MemoryCounterStore() if store is None else store


def main():
    port = int(os.environ.get('PORT', '3000'))
    store = PostgresCounterStore()
    store.initialise()
    with PingPongServer(('0.0.0.0', port), store) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        print(f'Stored ping count: {store.count()}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
