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
from urllib.request import urlopen

import main


class PageTest(unittest.TestCase):
    def setUp(self):
        self.markup = main.page()

    def test_has_input_limited_to_140_characters(self):
        self.assertIn('maxlength="140"', self.markup)
        self.assertRegex(self.markup, r'<input[^>]*type="text"')

    def test_has_send_button(self):
        self.assertRegex(self.markup, r'<button[^>]*>Send</button>')

    def test_lists_existing_todos(self):
        for todo in main.TODOS:
            self.assertIn(f'<li>{todo}</li>', self.markup)

    def test_includes_the_image(self):
        self.assertIn('src="/image"', self.markup)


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
        self.assertEqual(self.image_file.read_bytes(), b'fresh-image')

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
        data, source = main.cached_image(self.image_file, 600, self.failing_downloader())
        self.assertEqual((data, source), (None, 'unavailable'))

    def test_cache_survives_a_new_process(self):
        main.cached_image(self.image_file, 600, self.downloader())
        script = 'import main, sys; print(main.cached_image(%r, 600, lambda: b"never")[1])' % str(self.image_file)
        result = subprocess.run([sys.executable, '-c', script], cwd=str(Path(__file__).parent),
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), 'cache')


class ServerTest(unittest.TestCase):
    def test_startup_and_http(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = dict(os.environ, PORT='0', IMAGE_FILE=str(Path(directory.name) / 'image.jpg'))
        process = subprocess.Popen(
            [sys.executable, '-u', str(Path(__file__).with_name('main.py'))],
            env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True
        )
        try:
            output = queue.Queue()
            threading.Thread(target=lambda: output.put(process.stdout.readline()), daemon=True).start()
            line = output.get(timeout=10).strip()
            match = re.fullmatch(r'Server started in port (\d+)', line)
            self.assertIsNotNone(match, line)
            port = int(match.group(1))
            with urlopen(f'http://127.0.0.1:{port}/', timeout=5) as response:
                self.assertEqual(response.status, 200)
                body = response.read().decode('utf-8')
                self.assertIn('Todo application', body)
                self.assertIn('maxlength="140"', body)
            with urlopen(f'http://127.0.0.1:{port}/healthz', timeout=5) as response:
                self.assertEqual(response.read(), b'ok')
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdout.close()


if __name__ == '__main__':
    unittest.main()
