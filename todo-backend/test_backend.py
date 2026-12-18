import json
import unittest
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from main import TodoServer, parse_body
from store import EmptyTodo, MAX_LENGTH, MemoryTodoStore, PostgresTodoStore, TodoTooLong, validate


class ValidationTest(unittest.TestCase):
    def test_accepts_the_longest_allowed_todo(self):
        self.assertEqual(len(validate('a' * MAX_LENGTH)), MAX_LENGTH)

    def test_rejects_a_longer_todo(self):
        with self.assertRaises(TodoTooLong):
            validate('a' * (MAX_LENGTH + 1))

    def test_rejects_an_empty_todo(self):
        for value in ('', '   ', None):
            with self.assertRaises(EmptyTodo):
                validate(value)

    def test_trims_surrounding_whitespace(self):
        self.assertEqual(validate('  buy milk  '), 'buy milk')


class ParseBodyTest(unittest.TestCase):
    def test_json_body(self):
        self.assertEqual(parse_body('application/json', b'{"todo": "buy milk"}'), 'buy milk')

    def test_form_body(self):
        self.assertEqual(parse_body('application/x-www-form-urlencoded', b'todo=buy+milk'), 'buy milk')

    def test_json_array_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_body('application/json', b'["buy milk"]')


class BackendHTTPTest(unittest.TestCase):
    def setUp(self):
        self.store = MemoryTodoStore()
        self.server = TodoServer(('127.0.0.1', 0), self.store)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def get_todos(self):
        with urlopen(self.url + '/todos', timeout=5) as response:
            self.assertEqual(response.status, 200)
            return json.loads(response.read())['todos']

    def post_todo(self, content, as_form=False):
        if as_form:
            data = f'todo={content}'.encode('utf-8')
            content_type = 'application/x-www-form-urlencoded'
        else:
            data = json.dumps({'todo': content}).encode('utf-8')
            content_type = 'application/json'
        request = Request(self.url + '/todos', data=data,
                          headers={'Content-Type': content_type}, method='POST')
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())

    def test_starts_empty(self):
        self.assertEqual(self.get_todos(), [])

    def test_creates_and_lists_todos(self):
        self.assertEqual(self.post_todo('buy milk')[0], 201)
        self.post_todo('walk the dog', as_form=True)
        self.assertEqual(self.get_todos(), ['buy milk', 'walk the dog'])

    def test_marks_a_todo_done_by_id(self):
        self.post_todo('buy milk')
        with urlopen(self.url + '/todos', timeout=5) as response:
            items = json.loads(response.read())['items']
        self.assertEqual(items, [{'id': 1, 'content': 'buy milk', 'done': False}])
        request = Request(self.url + '/todos/1', data=b'', method='PUT')
        with urlopen(request, timeout=5) as response:
            self.assertEqual(json.loads(response.read()), {'id': 1, 'done': True})
        with urlopen(self.url + '/todos', timeout=5) as response:
            self.assertTrue(json.loads(response.read())['items'][0]['done'])
        self.assertEqual(self.get_todos(), ['buy milk'])

    def test_rejects_a_too_long_todo(self):
        with self.assertRaises(HTTPError) as error:
            self.post_todo('a' * (MAX_LENGTH + 1))
        self.assertEqual(error.exception.code, 400)
        self.assertEqual(self.get_todos(), [])

    def test_accepts_a_todo_at_the_limit(self):
        self.assertEqual(self.post_todo('a' * MAX_LENGTH)[0], 201)

    def test_rejects_an_empty_todo(self):
        with self.assertRaises(HTTPError) as error:
            self.post_todo('   ')
        self.assertEqual(error.exception.code, 400)

    def test_rejects_a_malformed_json_body(self):
        request = Request(self.url + '/todos', data=b'{not json',
                          headers={'Content-Type': 'application/json'}, method='POST')
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=5)
        self.assertEqual(error.exception.code, 400)

    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/unknown', timeout=5)
        self.assertEqual(error.exception.code, 404)

    def test_health_endpoint(self):
        with urlopen(self.url + '/healthz', timeout=5) as response:
            self.assertEqual(response.read(), b'ok')

    def test_readiness_depends_on_database(self):
        with urlopen(self.url + '/readyz', timeout=5) as response:
            self.assertEqual(response.read(), b'ready')
        self.store.list = lambda: (_ for _ in ()).throw(ConnectionError('database down'))
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + '/readyz', timeout=5)
        self.assertEqual(error.exception.code, 503)


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, statement, parameters=None):
        self.connection.statements.append((statement, parameters))
        if statement.startswith('INSERT INTO todos'):
            self.connection.rows.append((parameters[0],))

    def fetchall(self):
        return list(self.connection.rows)


class FakeConnection:
    closed = False

    def __init__(self):
        self.statements = []
        self.rows = []

    def cursor(self):
        return FakeCursor(self)


class PostgresTodoStoreTest(unittest.TestCase):
    def setUp(self):
        self.connection = FakeConnection()
        self.store = PostgresTodoStore('postgresql://test', lambda url: self.connection)

    def test_initialise_creates_the_table(self):
        self.store.initialise()
        self.assertIn('CREATE TABLE IF NOT EXISTS todos', self.connection.statements[0][0])

    def test_add_and_list(self):
        self.store.add('buy milk')
        self.store.add('  walk the dog ')
        self.assertEqual(self.store.list(), ['buy milk', 'walk the dog'])

    def test_add_validates_before_touching_the_database(self):
        with self.assertRaises(TodoTooLong):
            self.store.add('a' * (MAX_LENGTH + 1))
        self.assertEqual(self.connection.statements, [])

    def test_column_is_limited_in_the_schema(self):
        self.store.initialise()
        self.assertIn(f'varchar({MAX_LENGTH})', self.connection.statements[0][0])


if __name__ == '__main__':
    unittest.main()
