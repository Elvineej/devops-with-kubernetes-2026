import unittest
from threading import Thread
from urllib.request import urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from datetime import datetime
from uuid import UUID
from main import Handler, identifier


class HTTPStatusTest(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_status(self):
        for _ in range(2):
            with urlopen(self.url + '/', timeout=5) as response:
                self.assertEqual(response.status, 200)
                timestamp, value = response.read().decode().split(': ', 1)
                datetime.fromisoformat(timestamp)
                UUID(value)
                self.assertEqual(value, identifier)

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        self.assertEqual(error.exception.code, 404)


if __name__ == '__main__':
    unittest.main()