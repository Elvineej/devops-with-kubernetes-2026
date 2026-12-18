import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen
from main import PingPongServer


class PingPongTest(unittest.TestCase):
    def setUp(self):
        self.server = PingPongServer(('127.0.0.1', 0))
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request_pong(self):
        with urlopen(self.url + '/pingpong', timeout=10) as response:
            self.assertEqual(response.status, 200)
            return response.read().decode('utf-8')

    def test_sequential_counter(self):
        self.assertEqual(self.request_pong(), 'pong 0')
        self.assertEqual(self.request_pong(), 'pong 1')
        self.assertEqual(self.request_pong(), 'pong 2')

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        with error.exception as response:
            self.assertEqual(response.code, 404)
        self.assertEqual(self.request_pong(), 'pong 0')

    def test_concurrent_counter(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda _: self.request_pong(), range(12)))
        self.assertEqual(sorted(int(value.split()[1]) for value in results), list(range(12)))


if __name__ == '__main__':
    unittest.main()
