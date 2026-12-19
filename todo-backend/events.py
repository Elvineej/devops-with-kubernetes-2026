"""Best-effort NATS publishing for todo events (course exercise 4.6).

Uses the NATS text protocol directly over a socket so the backend needs no
async client. Publishing never raises and never blocks the HTTP request for
long: any failure is logged and swallowed, because a missing broadcast is
acceptable but a failed todo save is not.
"""
import json
import os
import socket

NATS_URL = os.environ.get('NATS_URL', '')
SUBJECT = os.environ.get('NATS_SUBJECT', 'todos.events')
PUBLISH_TIMEOUT_SECONDS = float(os.environ.get('NATS_PUBLISH_TIMEOUT_SECONDS', '2'))


def parse_nats_url(url):
    """Return (host, port) from nats://host:port (port defaults to 4222)."""
    rest = url.split('://', 1)[1] if '://' in url else url
    rest = rest.split('/', 1)[0]
    if '@' in rest:
        rest = rest.rsplit('@', 1)[1]
    if ':' in rest:
        host, port = rest.rsplit(':', 1)
        return host, int(port)
    return rest, 4222


def pub_frame(subject, payload):
    """The bytes of a NATS CONNECT + PUB + PING exchange."""
    connect = b'CONNECT {"verbose":false,"pedantic":false,"name":"todo-backend"}\r\n'
    body = payload if isinstance(payload, (bytes, bytearray)) else payload.encode('utf-8')
    pub = b'PUB ' + subject.encode('utf-8') + b' ' + str(len(body)).encode('utf-8') + b'\r\n' + body + b'\r\n'
    return connect + pub + b'PING\r\n'


def event_payload(action, todo):
    return json.dumps({'action': action, 'todo': str(todo)}).encode('utf-8')


def publish(action, todo, url=None, sender=None):
    """Publish one event. Returns True on success, False on any failure."""
    url = NATS_URL if url is None else url
    if not url:
        return False
    frame = pub_frame(SUBJECT, event_payload(action, todo))
    if sender is not None:
        return sender(url, frame)
    try:
        host, port = parse_nats_url(url)
        with socket.create_connection((host, port), timeout=PUBLISH_TIMEOUT_SECONDS) as sock:
            sock.settimeout(PUBLISH_TIMEOUT_SECONDS)
            try:
                sock.recv(4096)  # the server's INFO line
            except socket.timeout:
                pass
            sock.sendall(frame)
            response = b''
            while b'PONG\r\n' not in response:
                chunk = sock.recv(4096)
                if not chunk:
                    raise ConnectionError('NATS closed before PONG')
                response += chunk
                if b'-ERR' in response or len(response) > 16384:
                    raise ConnectionError('NATS rejected the publish')
        return True
    except Exception as error:  # noqa: BLE001 - broadcasting is best-effort
        print(f'WARNING could not publish todo event to NATS: {error}', flush=True)
        return False
