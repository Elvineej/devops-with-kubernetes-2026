"""Counter storage for the Ping-pong application."""
import os
from threading import Lock
from time import sleep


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


class MemoryCounterStore:
    """Used by the automated tests."""

    def __init__(self, count=0):
        self._count = count
        self._lock = Lock()

    def take_number(self):
        with self._lock:
            number = self._count
            self._count = number + 1
            return number

    def count(self):
        with self._lock:
            return self._count


class PostgresCounterStore:
    """Keeps the counter in a single row of the pings table."""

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
                        'CREATE TABLE IF NOT EXISTS pings ('
                        'id integer PRIMARY KEY, count integer NOT NULL DEFAULT 0)')
                    cursor.execute('INSERT INTO pings (id, count) VALUES (1, 0) '
                                   'ON CONFLICT (id) DO NOTHING')
                print('Connected to the database', flush=True)
                return
            except Exception as error:  # noqa: BLE001 - retried until the database is up
                last_error = error
                self._connection = None
                print(f'Database not ready ({attempt}/{attempts}): {error}', flush=True)
                sleep(delay)
        raise RuntimeError(f'database did not become available: {last_error}')

    def take_number(self):
        """Return the number for this request and persist the new total."""
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('UPDATE pings SET count = count + 1 WHERE id = 1 RETURNING count')
                total = cursor.fetchone()[0]
        return total - 1

    def count(self):
        with self._lock:
            with self.connection().cursor() as cursor:
                cursor.execute('SELECT count FROM pings WHERE id = 1')
                row = cursor.fetchone()
        return 0 if row is None else row[0]
