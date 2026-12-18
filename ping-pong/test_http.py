import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

from main import PingPongServer, read_count


class PingPongTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.pings_file = Path(self.directory.name) / 'pings.txt'
        self.start_server()

    def start_server(self):
        self.server = PingPongServer(('127.0.0.1', 0), self.pings_file)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.running = True

    def tearDown(self):
        self.stop_server()

    def stop_server(self):
        if not self.running:
            return
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.running = False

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
        self.assertEqual(read_count(self.pings_file), 12)

    def test_count_is_persisted_to_the_volume(self):
        self.request_pong()
        self.request_pong()
        self.assertEqual(self.pings_file.read_text(encoding='utf-8').strip(), '2')

    def test_count_survives_restart(self):
        self.request_pong()
        self.request_pong()
        self.stop_server()
        self.start_server()
        self.assertEqual(self.request_pong(), 'pong 2')
        self.assertEqual(read_count(self.pings_file), 3)

    def test_corrupt_count_falls_back_to_zero(self):
        self.pings_file.write_text('broken', encoding='utf-8')
        self.assertEqual(read_count(self.pings_file), 0)


if __name__ == '__main__':
    unittest.main()
