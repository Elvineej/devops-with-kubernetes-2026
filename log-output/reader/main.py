"""Log output reader: serves the latest status line written by the writer container."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LOG_FILE = Path(os.environ.get('LOG_FILE', '/shared/log.txt'))
PINGS_FILE = Path(os.environ.get('PINGS_FILE', '/data/pings.txt'))


def latest_status(log_file=None):
    log_file = LOG_FILE if log_file is None else log_file
    try:
        content = log_file.read_text(encoding='utf-8')
    except OSError:
        return None
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    return lines[-1] if lines else None


def ping_count(pings_file=None):
    pings_file = PINGS_FILE if pings_file is None else pings_file
    try:
        content = pings_file.read_text(encoding='utf-8').strip()
    except OSError:
        return 0
    try:
        return int(content)
    except ValueError:
        return 0


def report(log_file=None, pings_file=None):
    status = latest_status(log_file)
    if status is None:
        return None
    return f'{status}.\nPing / Pongs: {ping_count(pings_file)}'


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        body = report()
        if body is None:
            self.send_error(503, 'Log file is not available yet')
            return
        encoded = body.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        print('%s - %s' % (self.address_string(), format % args), flush=True)


def main():
    port = int(os.environ.get('PORT', '3000'))
    with ThreadingHTTPServer(('0.0.0.0', port), Handler) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
