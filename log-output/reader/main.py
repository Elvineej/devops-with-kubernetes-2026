"""Log output reader: serves the latest status line, the configuration and the pong count."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

LOG_FILE = Path(os.environ.get('LOG_FILE', '/shared/log.txt'))
INFORMATION_FILE = Path(os.environ.get('INFORMATION_FILE', '/config/information.txt'))
MESSAGE = os.environ.get('MESSAGE', '')
PING_PONG_URL = os.environ.get('PING_PONG_URL', 'http://ping-pong-svc/pings')
GREETER_URL = os.environ.get('GREETER_URL', '')  # e.g. http://greeter-svc (exercise 5.3)
REQUEST_TIMEOUT_SECONDS = float(os.environ.get('REQUEST_TIMEOUT_SECONDS', '5'))

_last_known_count = None
_count_lock = Lock()


def latest_status(log_file=None):
    log_file = LOG_FILE if log_file is None else Path(log_file)
    try:
        content = log_file.read_text(encoding='utf-8')
    except OSError:
        return None
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    return lines[-1] if lines else None


def information(information_file=None):
    information_file = INFORMATION_FILE if information_file is None else Path(information_file)
    try:
        return information_file.read_text(encoding='utf-8').strip()
    except OSError:
        return None


def fetch_ping_count(url=None, opener=None):
    """Read the pong total from the Ping-pong application over HTTP."""
    url = PING_PONG_URL if url is None else url
    global _last_known_count
    try:
        if opener is None:
            with urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                payload = response.read().decode('utf-8')
        else:
            payload = opener(url)
        count = int(payload.strip())
    except Exception as error:  # noqa: BLE001 - the last known value is served instead
        print(f'Could not read the pong count from {url}: {error}', flush=True)
        with _count_lock:
            return _last_known_count
    with _count_lock:
        _last_known_count = count
    return count


def fetch_greeting(url=None, opener=None):
    """Best-effort greeting from the greeter service (exercise 5.3). Disabled when unset."""
    url = GREETER_URL if url is None else url
    if not url:
        return None
    try:
        if opener is None:
            with urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return response.read().decode('utf-8').strip() or None
        return (opener(url) or '').strip() or None
    except Exception as error:  # noqa: BLE001 - a greeter outage must not break the page
        print(f'Could not read the greeting from {url}: {error}', flush=True)
        return None


def report(log_file=None, information_file=None, message=None, url=None, opener=None,
           greeter_url=None, greeter_opener=None):
    status = latest_status(log_file)
    if status is None:
        return None
    count = fetch_ping_count(url, opener)
    if count is None:
        return None
    greeting = fetch_greeting(greeter_url, greeter_opener)
    status_line = f'{greeting} {status}.' if greeting else f'{status}.'
    lines = []
    text = information(information_file)
    if text is not None:
        lines.append(f'file content: {text}')
    lines.append(f'env variable: MESSAGE={MESSAGE if message is None else message}')
    lines.append(status_line)
    lines.append(f'Ping / Pongs: {count}')
    return '\n'.join(lines)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/healthz':
            self.respond(200, b'ok', 'text/plain; charset=utf-8')
            return
        if self.path == '/readyz':
            try:
                with urlopen(PING_PONG_URL, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                    int(response.read().strip())
            except Exception as error:
                print(f'Ping-pong readiness check failed: {error}', flush=True)
                self.respond(503, b'ping-pong unavailable', 'text/plain; charset=utf-8')
                return
            self.respond(200, b'ready', 'text/plain; charset=utf-8')
            return
        if self.path != '/':
            self.send_error(404)
            return
        body = report()
        if body is None:
            self.send_error(503, 'Status is not available yet')
            return
        self.respond(200, body.encode('utf-8'), 'text/plain; charset=utf-8')

    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print('%s - %s' % (self.address_string(), format % args), flush=True)


def main():
    port = int(os.environ.get('PORT', '3000'))
    with ThreadingHTTPServer(('0.0.0.0', port), Handler) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
