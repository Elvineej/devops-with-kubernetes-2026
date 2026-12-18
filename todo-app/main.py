"""Todo application: serves the todo page, the cached image and the submit form."""
import html
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs
from urllib.request import urlopen

import backend

IMAGE_URL = os.environ.get('IMAGE_URL', 'https://picsum.photos/1200')
IMAGE_FILE = Path(os.environ.get('IMAGE_FILE', '/cache/image.jpg'))
IMAGE_MAX_AGE_SECONDS = float(os.environ.get('IMAGE_MAX_AGE_SECONDS', '600'))
FETCH_TIMEOUT_SECONDS = float(os.environ.get('FETCH_TIMEOUT_SECONDS', '10'))
TODO_MAX_LENGTH = int(os.environ.get('TODO_MAX_LENGTH', '140'))
MAX_BODY_BYTES = 64 * 1024

fetch_lock = Lock()


def download_image(url=None, timeout=None):
    """Download the image bytes. Separated so that tests can replace it."""
    with urlopen(IMAGE_URL if url is None else url,
                 timeout=FETCH_TIMEOUT_SECONDS if timeout is None else timeout) as response:
        return response.read()


def cache_age_seconds(image_file=None, now=None):
    image_file = IMAGE_FILE if image_file is None else Path(image_file)
    try:
        modified = image_file.stat().st_mtime
    except OSError:
        return None
    current = (datetime.now(timezone.utc) if now is None else now).timestamp()
    return current - modified


def store_image(data, image_file=None):
    image_file = IMAGE_FILE if image_file is None else Path(image_file)
    image_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = image_file.with_name(image_file.name + '.tmp')
    temporary.write_bytes(data)
    os.replace(temporary, image_file)


def cached_image(image_file=None, max_age=None, downloader=None):
    """Return (image_bytes, source) or (None, reason) when no image is available."""
    image_file = IMAGE_FILE if image_file is None else Path(image_file)
    max_age = IMAGE_MAX_AGE_SECONDS if max_age is None else max_age
    downloader = download_image if downloader is None else downloader
    with fetch_lock:
        age = cache_age_seconds(image_file)
        if age is not None and age < max_age:
            return image_file.read_bytes(), 'cache'
        try:
            data = downloader()
        except Exception as error:  # noqa: BLE001 - any failure falls back to the cached copy
            print(f'Image download failed: {error}', flush=True)
            if age is not None:
                return image_file.read_bytes(), 'stale-cache'
            return None, 'unavailable'
        store_image(data, image_file)
        print(f'Stored a new image of {len(data)} bytes', flush=True)
        return data, 'download'


def page(todos=None, notice=None):
    if todos:
        rows = []
        for todo in todos:
            if isinstance(todo, dict):
                content = html.escape(str(todo['content']))
                if todo.get('done'):
                    rows.append(f'      <li><s>{content}</s> (Done)</li>')
                else:
                    todo_id = int(todo['id'])
                    rows.append(f'      <li>{content} <form method="post" '
                                f'action="/todos/{todo_id}/done">'
                                '<button type="submit">Done</button></form></li>')
            else:
                rows.append(f'      <li>{html.escape(str(todo))}</li>')
        items = '\n'.join(rows)
    else:
        items = '      <li class="empty">No todos yet.</li>'
    banner = f'  <p class="notice">{html.escape(notice)}</p>\n' if notice else ''
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Todo application</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 0 auto; max-width: 40rem; padding: 2rem 1rem; }}
    img {{ max-width: 100%; height: auto; border-radius: 0.5rem; }}
    form {{ display: flex; gap: 0.5rem; margin: 1.5rem 0 1rem; }}
    input {{ flex: 1; padding: 0.5rem; font-size: 1rem; }}
    button {{ padding: 0.5rem 1rem; font-size: 1rem; }}
    ul {{ padding-left: 1.25rem; }}
    .empty {{ color: #666; list-style: none; margin-left: -1.25rem; }}
    .notice {{ background: #fff4e5; border-left: 4px solid #d97706; padding: 0.75rem; }}
  </style>
</head>
<body>
  <h1>Todo application</h1>
  <img src="/image" alt="Random image">
{banner}  <form method="post" action="/todos">
    <input type="text" name="todo" maxlength="{TODO_MAX_LENGTH}" placeholder="What needs doing?" required>
    <button type="submit">Send</button>
  </form>
  <ul>
{items}
  </ul>
  <form method="post" action="/break">
    <button type="submit">Break the app</button>
  </form>
</body>
</html>
"""


def render_page():
    try:
        return page(backend.list_items())
    except backend.BackendUnavailable as error:
        print(f'Could not read the todos: {error}', flush=True)
        return page([], 'The todo service is unavailable, so the list cannot be shown.')


class Handler(BaseHTTPRequestHandler):
    healthy = True

    def do_GET(self):
        if self.path == '/healthz':
            status = 200 if self.healthy else 500
            self.respond(status, b'ok' if self.healthy else b'broken', 'text/plain; charset=utf-8')
            return
        if self.path == '/readyz':
            if not self.healthy:
                self.respond(503, b'application broken', 'text/plain; charset=utf-8')
                return
            try:
                backend.list_todos()
            except backend.BackendUnavailable:
                self.respond(503, b'todo backend unavailable', 'text/plain; charset=utf-8')
                return
            self.respond(200, b'ready', 'text/plain; charset=utf-8')
            return
        if not self.healthy:
            self.respond(503, b'application broken', 'text/plain; charset=utf-8')
            return
        if self.path == '/':
            self.respond(200, render_page().encode('utf-8'), 'text/html; charset=utf-8')
            return
        if self.path == '/image':
            data, source = cached_image()
            if data is None:
                self.send_error(503, 'Image is not available')
                return
            self.respond(200, data, 'image/jpeg', {'X-Image-Source': source})
            return
        self.send_error(404)

    def do_POST(self):
        if self.path == '/break':
            type(self).healthy = False
            self.respond(200, b'Application broken; Kubernetes will restart this pod.',
                         'text/plain; charset=utf-8')
            return
        if not self.healthy:
            self.respond(503, b'application broken', 'text/plain; charset=utf-8')
            return
        parts = self.path.strip('/').split('/')
        if len(parts) == 3 and parts[0] == 'todos' and parts[1].isdigit() and parts[2] == 'done':
            try:
                backend.mark_done(int(parts[1]))
            except backend.TodoRejected:
                self.send_error(404, 'Todo not found')
                return
            except backend.BackendUnavailable:
                self.send_error(503, 'Todo service unavailable')
                return
            self.send_response(303)
            self.send_header('Location', '/')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if self.path != '/todos':
            self.send_error(404)
            return
        length = int(self.headers.get('Content-Length') or 0)
        if length > MAX_BODY_BYTES:
            self.send_error(413, 'Request body is too large')
            return
        raw = self.rfile.read(length) if length else b''
        fields = parse_qs(raw.decode('utf-8', errors='replace'), keep_blank_values=True)
        content = (fields.get('todo') or [''])[0]
        try:
            backend.create_todo(content)
        except backend.TodoRejected as error:
            print(f'The backend rejected a todo: {error}', flush=True)
            self.respond(400, page(self.safe_todos(),
                                   f'The todo was rejected. Todos must be 1 to '
                                   f'{TODO_MAX_LENGTH} characters.').encode('utf-8'),
                         'text/html; charset=utf-8')
            return
        except backend.BackendUnavailable as error:
            print(f'Could not create a todo: {error}', flush=True)
            self.respond(503, page(self.safe_todos(),
                                   'The todo service is unavailable, '
                                   'so the todo was not saved.').encode('utf-8'),
                         'text/html; charset=utf-8')
            return
        self.send_response(303)
        self.send_header('Location', '/')
        self.send_header('Content-Length', '0')
        self.end_headers()

    @staticmethod
    def safe_todos():
        try:
            return backend.list_items()
        except backend.BackendUnavailable:
            return []

    def respond(self, status, body, content_type, extra_headers=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print('%s - %s' % (self.address_string(), format % args), flush=True)


def main():
    port = int(os.environ.get('PORT', '3000'))
    with ThreadingHTTPServer(('0.0.0.0', port), Handler) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        print(f'Todo backend: {backend.BACKEND_URL}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
