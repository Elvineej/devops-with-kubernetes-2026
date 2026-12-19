import unittest
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import main


class GreeterTest(unittest.TestCase):
    def setUp(self):
        from http.server import ThreadingHTTPServer
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), main.Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()

    def test_greeting(self):
        main.GREETING = 'hello'
        with urlopen(self.url + '/', timeout=5) as r:
            self.assertEqual(r.status, 200)
            self.assertEqual(r.read().decode(), 'hello')

    def test_health(self):
        with urlopen(self.url + '/healthz', timeout=5) as r:
            self.assertEqual(r.read(), b'ok')

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as e:
            urlopen(self.url + '/nope', timeout=5)
        self.assertEqual(e.exception.code, 404)


if __name__ == '__main__':
    unittest.main()
