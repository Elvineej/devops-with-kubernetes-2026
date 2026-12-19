import tempfile
from io import BytesIO
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import main


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.log_file = Path(self.directory.name) / 'log.txt'
        self.information_file = Path(self.directory.name) / 'information.txt'
        main._last_known_count = None

    def report(self, opener=lambda url: '3'):
        return main.report(self.log_file, self.information_file, 'hello world',
                           'http://ping-pong/pings', opener)

    def test_missing_log_returns_none(self):
        self.assertIsNone(self.report())

    def test_full_report(self):
        self.log_file.write_text('2026-05-18T12:15:17.705Z: 8523ecb1\n', encoding='utf-8')
        self.information_file.write_text('this text is from file\n', encoding='utf-8')
        self.assertEqual(self.report(), '\n'.join([
            'file content: this text is from file',
            'env variable: MESSAGE=hello world',
            '2026-05-18T12:15:17.705Z: 8523ecb1.',
            'Ping / Pongs: 3',
        ]))

    def test_latest_line_is_used(self):
        self.log_file.write_text('a: 1\nb: 2\n', encoding='utf-8')
        self.assertIn('b: 2.', self.report())

    def test_greeting_is_prepended_when_the_greeter_responds(self):
        self.log_file.write_text('2026-05-18T12:15:17.705Z: abc\n', encoding='utf-8')
        out = main.report(self.log_file, self.information_file, 'hi',
                          'http://ping-pong/pings', lambda url: '3',
                          greeter_url='http://greeter', greeter_opener=lambda url: 'hello')
        self.assertIn('hello 2026-05-18T12:15:17.705Z: abc.', out)

    def test_greeting_absent_when_greeter_unset(self):
        self.log_file.write_text('2026-05-18T12:15:17.705Z: abc\n', encoding='utf-8')
        out = self.report()
        self.assertIn('2026-05-18T12:15:17.705Z: abc.', out)
        self.assertNotIn('hello 2026', out)

    def test_report_without_the_configuration_file(self):
        self.log_file.write_text('a: 1\n', encoding='utf-8')
        lines = self.report().splitlines()
        self.assertEqual(lines[0], 'env variable: MESSAGE=hello world')

    def test_count_comes_over_http(self):
        self.log_file.write_text('a: 1\n', encoding='utf-8')
        seen = []

        def opener(url):
            seen.append(url)
            return '7\n'

        self.assertIn('Ping / Pongs: 7', self.report(opener))
        self.assertEqual(seen, ['http://ping-pong/pings'])

    def test_last_known_count_is_served_when_ping_pong_is_unreachable(self):
        self.log_file.write_text('a: 1\n', encoding='utf-8')
        self.report(lambda url: '4')

        def broken(url):
            raise OSError('connection refused')

        self.assertIn('Ping / Pongs: 4', self.report(broken))

    def test_report_is_unavailable_before_any_count_is_known(self):
        self.log_file.write_text('a: 1\n', encoding='utf-8')

        def broken(url):
            raise OSError('connection refused')

        self.assertIsNone(self.report(broken))


class ReaderHTTPTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        main.LOG_FILE = Path(self.directory.name) / 'log.txt'
        main.INFORMATION_FILE = Path(self.directory.name) / 'information.txt'
        main.MESSAGE = 'hello world'
        main._last_known_count = 3
        main.fetch_ping_count = lambda url=None, opener=None: 3
        self.addCleanup(lambda: setattr(main, 'fetch_ping_count', original))
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), main.Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_serves_the_report(self):
        main.LOG_FILE.write_text('2026-05-18T12:15:17.705Z: abc\n', encoding='utf-8')
        main.INFORMATION_FILE.write_text('this text is from file', encoding='utf-8')
        with urlopen(self.url + '/', timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read().decode('utf-8'), '\n'.join([
                'file content: this text is from file',
                'env variable: MESSAGE=hello world',
                '2026-05-18T12:15:17.705Z: abc.',
                'Ping / Pongs: 3',
            ]))

    def test_unavailable_before_the_first_write(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/', timeout=5)
        self.assertEqual(error.exception.code, 503)

    def test_health_endpoint(self):
        with urlopen(self.url + '/healthz', timeout=5) as response:
            self.assertEqual(response.read(), b'ok')

    def test_readiness_depends_on_ping_pong(self):
        original_urlopen = main.urlopen
        self.addCleanup(lambda: setattr(main, 'urlopen', original_urlopen))
        main.urlopen = lambda *args, **kwargs: BytesIO(b'3')
        with urlopen(self.url + '/readyz', timeout=5) as response:
            self.assertEqual(response.read(), b'ready')
        main.urlopen = lambda *args, **kwargs: (_ for _ in ()).throw(ConnectionError('down'))
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/readyz', timeout=5)
        self.assertEqual(error.exception.code, 503)

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        self.assertEqual(error.exception.code, 404)


original = main.fetch_ping_count

if __name__ == '__main__':
    unittest.main()
