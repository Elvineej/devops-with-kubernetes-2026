"""Todo storage for the todo backend."""
import os
from threading import Lock
from time import sleep

MAX_LENGTH = 140


class TodoTooLong(ValueError):
    """Raised when a todo exceeds the allowed length."""


class EmptyTodo(ValueError):
    """Raised when a todo has no content."""


def validate(content):
    content = (content or '').strip()
    if not content:
        raise EmptyTodo('a todo must not be empty')
    if len(content) > MAX_LENGTH:
        raise TodoTooLong(f'a todo must be at most {MAX_LENGTH} characters, got {len(content)}')
    return content


def database_url():
    url = os.environ.get('DATABASE_URL')
    if url:
        return url
    host = os.environ['POSTGRES_HOST']
    port = os.environ.get('POSTGRES_PORT', '5432')
    database = os.environ['POSTGRES_DATABASE']
    user = os.environ['POSTGRES_USER']
    password = os.environ['POSTGRES_PASSWORD']
    return f'postgresql://{user}:{password}@{host}:{port}/{database}'


class MemoryTodoStore:
    """Used by the automated tests."""

    def __init__(self):
        self._todos = []
        self._done = set()
        self._lock = Lock()

    def add(self, content):
        content = validate(content)
        with self._lock:
            self._todos.append(content)
        return content

    def list(self):
        with self._lock:
            return list(self._todos)

    def list_items(self):
        with self._lock:
            return [{'id': index, 'content': content, 'done': index in self._done}
                    for index, content in enumerate(self._todos, start=1)]

    def mark_done(self, todo_id):
        with self._lock:
            if todo_id < 1 or todo_id > len(self._todos):
                return False
            self._done.add(todo_id)
            return True


class PostgresTodoStore:
    def __init__(self, url=None, connect=None):
        self._url = database_url() if url is None else url
        self._connect = connect
        self._lock = Lock()
        self._connection = None

    def connection(self):
        if self._connection is None or getattr(self._connection, 'closed', False):
            if self._connect is not None:
                self._connection = self._connect(self._url)
            else:
                import psycopg
                self._connection = psycopg.connect(self._url, autocommit=True)
        return self._connection

    def initialise(self, attempts=30, delay=2.0):
        last_error = None
        for attempt in range(1, attempts + 1):
            try:
                with self.connection().cursor() as cursor:
                    cursor.execute(
                        'CREATE TABLE IF NOT EXISTS todos ('
                        'id serial PRIMARY KEY, '
                        f'content varchar({MAX_LENGTH}) NOT NULL, '
                        'created_at timestamptz NOT NULL DEFAULT now())')
                    cursor.execute('ALTER TABLE todos ADD COLUMN IF NOT EXISTS '
                                   'done boolean NOT NULL DEFAULT false')
                print('Connected to the database', flush=True)
                return
            except Exception as error:  # noqa: BLE001 - retried until the database is up
                last_error = error
                self._connection = None
                print(f'Database not ready ({attempt}/{attempts}): {error}', flush=True)
                sleep(delay)
        raise RuntimeError(f'database did not become available: {last_error}')

    def add(self, content):
        content = validate(content)
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('INSERT INTO todos (content) VALUES (%s)', (content,))
        return content

    def list(self):
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('SELECT content FROM todos ORDER BY id')
                rows = cursor.fetchall()
        return [row[0] for row in rows]

    def list_items(self):
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('SELECT id, content, done FROM todos ORDER BY id')
                rows = cursor.fetchall()
        return [{'id': row[0], 'content': row[1], 'done': row[2]} for row in rows]

    def mark_done(self, todo_id):
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('UPDATE todos SET done = true WHERE id = %s RETURNING id',
                               (todo_id,))
                return cursor.fetchone() is not None
