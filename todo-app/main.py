"""Todo application: serves the todo page and a cached random image."""
import html
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

IMAGE_URL = os.environ.get('IMAGE_URL', 'https://picsum.photos/1200')
IMAGE_FILE = Path(os.environ.get('IMAGE_FILE', '/cache/image.jpg'))
IMAGE_MAX_AGE_SECONDS = float(os.environ.get('IMAGE_MAX_AGE_SECONDS', '600'))
FETCH_TIMEOUT_SECONDS = float(os.environ.get('FETCH_TIMEOUT_SECONDS', '10'))
TODO_MAX_LENGTH = 140

TODOS = [
    'Finish the Kubernetes exercises',
    'Read about persistent volumes',
    'Buy more coffee',
]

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


def page():
    items = '\n'.join(f'      <li>{html.escape(todo)}</li>' for todo in TODOS)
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
  </style>
</head>
<body>
  <h1>Todo application</h1>
  <img src="/image" alt="Random image">
  <form onsubmit="return false;">
    <input type="text" name="todo" maxlength="{TODO_MAX_LENGTH}" placeholder="What needs doing?" required>
    <button type="submit">Send</button>
  </form>
  <ul>
{items}
  </ul>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.respond(200, page().encode('utf-8'), 'text/html; charset=utf-8')
            return
        if self.path == '/image':
            data, source = cached_image()
            if data is None:
                self.send_error(503, 'Image is not available')
                return
            self.respond(200, data, 'image/jpeg', {'X-Image-Source': source})
            return
        if self.path == '/healthz':
            self.respond(200, b'ok', 'text/plain; charset=utf-8')
            return
        self.send_error(404)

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
        server.serve_forever()


if __name__ == '__main__':
    main()
