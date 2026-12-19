"""Greeter service (exercise 5.3): answers GET / with a greeting."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GREETING = os.environ.get('GREETING', 'hello')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/healthz':
            self.respond(200, b'ok')
            return
        if self.path != '/':
            self.send_error(404)
            return
        self.respond(200, GREETING.encode('utf-8'))

    def respond(self, status, body):
        self.send_response(status)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print('%s - %s' % (self.address_string(), fmt % args), flush=True)


def main():
    port = int(os.environ.get('PORT', '3000'))
    with ThreadingHTTPServer(('0.0.0.0', port), Handler) as server:
        print(f'Greeter started in port {server.server_port} with greeting "{GREETING}"', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
