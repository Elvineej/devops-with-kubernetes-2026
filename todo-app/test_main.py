import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import backend
import main


class PageTest(unittest.TestCase):
    def test_has_input_limited_to_140_characters(self):
        markup = main.page([])
        self.assertIn('maxlength="140"', markup)
        self.assertRegex(markup, r'<input[^>]*type="text"')

    def test_has_send_button_posting_to_the_backend_route(self):
        markup = main.page([])
        self.assertRegex(markup, r'<button[^>]*>Send</button>')
        self.assertIn('method="post" action="/todos"', markup)

    def test_renders_the_todos(self):
        markup = main.page(['buy milk', 'walk the dog'])
        self.assertIn('<li>buy milk</li>', markup)
        self.assertIn('<li>walk the dog</li>', markup)

    def test_shows_done_controls_and_state(self):
        markup = main.page([{'id': 1, 'content': 'buy milk', 'done': False},
                            {'id': 2, 'content': 'walk dog', 'done': True}])
        self.assertIn('action="/todos/1/done"', markup)
        self.assertIn('<s>walk dog</s> (Done)', markup)

    def test_escapes_todo_content(self):
        self.assertIn('&lt;script&gt;', main.page(['<script>']))

    def test_shows_a_placeholder_when_there_are_no_todos(self):
        self.assertIn('No todos yet.', main.page([]))

    def test_shows_a_notice(self):
        self.assertIn('something went wrong', main.page([], 'something went wrong'))

    def test_includes_the_image(self):
        self.assertIn('src="/image"', main.page([]))


class BackendClientTest(unittest.TestCase):
    def test_list_todos_parses_the_document(self):
        todos = backend.list_todos('http://backend/todos', lambda url: json.dumps({'todos': ['a', 'b']}))
        self.assertEqual(todos, ['a', 'b'])

    def test_list_todos_reports_an_unreachable_backend(self):
        def broken(url):
            raise OSError('connection refused')

        with self.assertRaises(backend.BackendUnavailable):
            backend.list_todos('http://backend/todos', broken)

    def test_list_todos_reports_a_malformed_document(self):
        with self.assertRaises(backend.BackendUnavailable):
            backend.list_todos('http://backend/todos', lambda url: 'not json')

    def test_create_todo_passes_the_content(self):
        seen = []
        backend.create_todo('buy milk', 'http://backend/todos',
                            lambda url, content: seen.append((url, content)) or 201)
        self.assertEqual(seen, [('http://backend/todos', 'buy milk')])

    def test_create_todo_separates_rejection_from_outage(self):
        class Rejected(Exception):
            code = 400

        with self.assertRaises(backend.TodoRejected):
            backend.create_todo('x', 'http://backend/todos',
                                lambda url, content: (_ for _ in ()).throw(Rejected()))
        with self.assertRaises(backend.BackendUnavailable):
            backend.create_todo('x', 'http://backend/todos',
                                lambda url, content: (_ for _ in ()).throw(OSError('down')))


class ImageCacheTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.image_file = Path(self.directory.name) / 'image.jpg'
        self.calls = 0

    def downloader(self, payload=b'fresh-image'):
        def download():
            self.calls += 1
            return payload
        return download

    def failing_downloader(self):
        def download():
            self.calls += 1
            raise OSError('network is unavailable')
        return download

    def test_downloads_when_cache_is_empty(self):
        data, source = main.cached_image(self.image_file, 600, self.downloader())
        self.assertEqual((data, source, self.calls), (b'fresh-image', 'download', 1))

    def test_serves_cache_within_max_age(self):
        main.cached_image(self.image_file, 600, self.downloader())
        data, source = main.cached_image(self.image_file, 600, self.downloader(b'second-image'))
        self.assertEqual((data, source, self.calls), (b'fresh-image', 'cache', 1))

    def test_refreshes_after_max_age(self):
        main.cached_image(self.image_file, 600, self.downloader())
        aged = time.time() - 601
        os.utime(self.image_file, (aged, aged))
        data, source = main.cached_image(self.image_file, 600, self.downloader(b'second-image'))
        self.assertEqual((data, source, self.calls), (b'second-image', 'download', 2))

    def test_falls_back_to_stale_cache_when_download_fails(self):
        main.cached_image(self.image_file, 600, self.downloader())
        aged = time.time() - 601
        os.utime(self.image_file, (aged, aged))
        data, source = main.cached_image(self.image_file, 600, self.failing_downloader())
        self.assertEqual((data, source), (b'fresh-image', 'stale-cache'))

    def test_reports_unavailable_without_any_cache(self):
        self.assertEqual(main.cached_image(self.image_file, 600, self.failing_downloader()),
                         (None, 'unavailable'))

    def test_cache_survives_a_new_process(self):
        main.cached_image(self.image_file, 600, self.downloader())
        script = 'import main; print(main.cached_image(%r, 600, lambda: b"never")[1])' % str(self.image_file)
        result = subprocess.run([sys.executable, '-c', script], cwd=str(Path(__file__).parent),
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), 'cache')


class ConfigurationTest(unittest.TestCase):
    def test_every_setting_comes_from_the_environment(self):
        source = Path(__file__).with_name('main.py').read_text(encoding='utf-8')
        client = Path(__file__).with_name('backend.py').read_text(encoding='utf-8')
        for setting in ('PORT', 'IMAGE_URL', 'IMAGE_FILE', 'IMAGE_MAX_AGE_SECONDS', 'TODO_MAX_LENGTH'):
            self.assertIn(f"environ.get('{setting}'", source)
        self.assertIn("environ.get('TODO_BACKEND_URL'", client)

    def test_no_hard_coded_service_hosts_outside_the_defaults(self):
        source = Path(__file__).with_name('main.py').read_text(encoding='utf-8')
        self.assertNotIn('http://todo-backend', source)


class ServerTest(unittest.TestCase):
    """Runs the real server against a stub backend."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.stub = subprocess.Popen(
            [sys.executable, '-u', '-c', STUB_BACKEND],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(self.terminate, self.stub)
        self.backend_port = int(self.stub.stdout.readline().strip())
        env = dict(os.environ,
                   PORT='0',
                   IMAGE_FILE=str(Path(self.directory.name) / 'image.jpg'),
                   IMAGE_URL='http://127.0.0.1:1/missing',
                   TODO_BACKEND_URL=f'http://127.0.0.1:{self.backend_port}/todos')
        self.app = subprocess.Popen(
            [sys.executable, '-u', str(Path(__file__).with_name('main.py'))],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(self.terminate, self.app)
        line = self.read_line(self.app)
        match = re.fullmatch(r'Server started in port (\d+)', line)
        self.assertIsNotNone(match, line)
        self.url = f'http://127.0.0.1:{match.group(1)}'

    @staticmethod
    def read_line(process):
        result = queue.Queue()
        threading.Thread(target=lambda: result.put(process.stdout.readline()), daemon=True).start()
        return result.get(timeout=10).strip()

    @staticmethod
    def terminate(process):
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdout.close()

    def test_page_lists_the_backend_todos(self):
        with urlopen(self.url + '/', timeout=5) as response:
            body = response.read().decode('utf-8')
        self.assertIn('<li>seeded todo</li>', body)
        self.assertIn('maxlength="140"', body)

    def test_submitting_the_form_creates_a_todo(self):
        request = Request(self.url + '/todos',
                          data=urlencode({'todo': 'written by the form'}).encode('utf-8'),
                          headers={'Content-Type': 'application/x-www-form-urlencoded'},
                          method='POST')
        with urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertIn('<li>written by the form</li>', response.read().decode('utf-8'))

    def test_health_endpoint(self):
        with urlopen(self.url + '/healthz', timeout=5) as response:
            self.assertEqual(response.read(), b'ok')
        with urlopen(self.url + '/readyz', timeout=5) as response:
            self.assertEqual(response.read(), b'ready')

    def test_break_button_makes_the_process_unhealthy(self):
        with urlopen(self.url + '/', timeout=5) as response:
            self.assertIn('Break the app', response.read().decode('utf-8'))
        request = Request(self.url + '/break', data=b'', method='POST')
        with urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 200)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/healthz', timeout=5)
        self.assertEqual(error.exception.code, 500)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/readyz', timeout=5)
        self.assertEqual(error.exception.code, 503)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/', timeout=5)
        self.assertEqual(error.exception.code, 503)


STUB_BACKEND = """
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

TODOS = ['seeded todo']


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({'todos': TODOS}).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get('Content-Length') or 0)
        fields = parse_qs(self.rfile.read(length).decode('utf-8'))
        TODOS.append(fields['todo'][0])
        self.send_response(201)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
print(server.server_port, flush=True)
server.serve_forever()
"""

if __name__ == '__main__':
    unittest.main()
