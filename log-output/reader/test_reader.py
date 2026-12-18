import tempfile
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
        self.log_file = Path(self.directory.name) / 'log.txt'
        self.pings_file = Path(self.directory.name) / 'pings.txt'
        self.addCleanup(self.directory.cleanup)

    def test_missing_log_returns_none(self):
        self.assertIsNone(main.report(self.log_file, self.pings_file))

    def test_latest_line_is_used(self):
        self.log_file.write_text('2020-03-30T12:15:12.705Z: abc\n2020-03-30T12:15:17.705Z: abc\n', encoding='utf-8')
        self.assertEqual(main.report(self.log_file, self.pings_file),
                         '2020-03-30T12:15:17.705Z: abc.\nPing / Pongs: 0')

    def test_ping_count_is_included(self):
        self.log_file.write_text('2020-03-30T12:15:17.705Z: abc\n', encoding='utf-8')
        self.pings_file.write_text('3\n', encoding='utf-8')
        self.assertEqual(main.report(self.log_file, self.pings_file),
                         '2020-03-30T12:15:17.705Z: abc.\nPing / Pongs: 3')

    def test_unreadable_ping_count_falls_back_to_zero(self):
        self.pings_file.write_text('not-a-number', encoding='utf-8')
        self.assertEqual(main.ping_count(self.pings_file), 0)


class ReaderHTTPTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        main.LOG_FILE = Path(self.directory.name) / 'log.txt'
        main.PINGS_FILE = Path(self.directory.name) / 'pings.txt'
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), main.Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_serves_report(self):
        main.LOG_FILE.write_text('2020-03-30T12:15:17.705Z: abc\n', encoding='utf-8')
        main.PINGS_FILE.write_text('2', encoding='utf-8')
        with urlopen(self.url + '/', timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read().decode('utf-8'),
                             '2020-03-30T12:15:17.705Z: abc.\nPing / Pongs: 2')

    def test_unavailable_before_first_write(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/', timeout=5)
        self.assertEqual(error.exception.code, 503)

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        self.assertEqual(error.exception.code, 404)


if __name__ == '__main__':
    unittest.main()
