import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

from main import PingPongServer
from store import MemoryCounterStore, PostgresCounterStore


class PingPongTest(unittest.TestCase):
    def setUp(self):
        self.store = MemoryCounterStore()
        self.server = PingPongServer(('127.0.0.1', 0), self.store)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def get(self, path):
        with urlopen(self.url + path, timeout=10) as response:
            self.assertEqual(response.status, 200)
            return response.read().decode('utf-8')

    def test_sequential_counter(self):
        self.assertEqual(self.get('/pingpong'), 'pong 0')
        self.assertEqual(self.get('/pingpong'), 'pong 1')
        self.assertEqual(self.get('/pingpong'), 'pong 2')

    def test_root_path_also_answers(self):
        self.assertEqual(self.get('/'), 'pong 0')
        self.assertEqual(self.get('/pingpong'), 'pong 1')

    def test_pings_endpoint_reports_the_total(self):
        self.assertEqual(self.get('/pings'), '0')
        self.get('/pingpong')
        self.get('/pingpong')
        self.assertEqual(self.get('/pings'), '2')

    def test_pings_endpoint_does_not_count_as_a_request(self):
        self.get('/pings')
        self.assertEqual(self.get('/pingpong'), 'pong 0')

    def test_readiness_depends_on_database(self):
        self.assertEqual(self.get('/readyz'), 'ready')
        self.store.count = lambda: (_ for _ in ()).throw(ConnectionError('database down'))
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/readyz', timeout=5)
        self.assertEqual(error.exception.code, 503)

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        with error.exception as response:
            self.assertEqual(response.code, 404)

    def test_concurrent_counter(self):
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda _: self.get('/pingpong'), range(12)))
        self.assertEqual(sorted(int(value.split()[1]) for value in results), list(range(12)))
        self.assertEqual(self.get('/pings'), '12')

    def test_counter_continues_from_the_store(self):
        self.store._count = 7
        self.assertEqual(self.get('/pingpong'), 'pong 7')


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, statement, *args):
        self.connection.statements.append(statement)
        if 'UPDATE pings' in statement:
            self.connection.count += 1
            self.row = (self.connection.count,)
        elif 'SELECT count' in statement:
            self.row = (self.connection.count,)
        else:
            self.row = None

    def fetchone(self):
        return self.row


class FakeConnection:
    closed = False

    def __init__(self):
        self.statements = []
        self.count = 0

    def cursor(self):
        return FakeCursor(self)


class PostgresCounterStoreTest(unittest.TestCase):
    def setUp(self):
        self.connection = FakeConnection()
        self.store = PostgresCounterStore('postgresql://test', lambda url: self.connection)

    def test_initialise_creates_the_table_and_the_row(self):
        self.store.initialise()
        joined = ' '.join(self.connection.statements)
        self.assertIn('CREATE TABLE IF NOT EXISTS pings', joined)
        self.assertIn('ON CONFLICT (id) DO NOTHING', joined)

    def test_take_number_returns_the_previous_total(self):
        self.assertEqual(self.store.take_number(), 0)
        self.assertEqual(self.store.take_number(), 1)
        self.assertEqual(self.store.count(), 2)

    def test_initialise_retries_until_the_database_answers(self):
        attempts = {'count': 0}

        def flaky(url):
            attempts['count'] += 1
            if attempts['count'] < 3:
                raise OSError('connection refused')
            return self.connection

        store = PostgresCounterStore('postgresql://test', flaky)
        store.initialise(attempts=5, delay=0)
        self.assertEqual(attempts['count'], 3)

    def test_initialise_gives_up_eventually(self):
        store = PostgresCounterStore('postgresql://test', lambda url: (_ for _ in ()).throw(OSError('down')))
        with self.assertRaises(RuntimeError):
            store.initialise(attempts=2, delay=0)


if __name__ == '__main__':
    unittest.main()
