"""Todo backend: stores the todo items and logs every request."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from store import EmptyTodo, MAX_LENGTH, MemoryTodoStore, PostgresTodoStore, TodoTooLong
import events

MAX_BODY_BYTES = 64 * 1024


def parse_body(content_type, raw):
    """Accept both a JSON document and a submitted HTML form."""
    text = raw.decode('utf-8', errors='replace')
    if 'application/json' in (content_type or ''):
        document = json.loads(text)
        if not isinstance(document, dict):
            raise ValueError('the request body must be a JSON object')
        return document.get('todo', document.get('content', ''))
    fields = parse_qs(text, keep_blank_values=True)
    values = fields.get('todo') or fields.get('content') or ['']
    return values[0]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ('/todos', '/todos/'):
            todos = self.server.store.list()
            self.log_event('info', f'returned {len(todos)} todos')
            items = self.server.store.list_items()
            self.respond(200, json.dumps({'todos': todos, 'items': items}).encode('utf-8'),
                         'application/json')
            return
        if self.path == '/healthz':
            self.respond(200, b'ok', 'text/plain; charset=utf-8')
            return
        if self.path == '/readyz':
            try:
                self.server.store.list()
            except Exception as error:
                self.log_event('warning', f'database readiness failed: {error}')
                self.respond(503, b'database unavailable', 'text/plain; charset=utf-8')
                return
            self.respond(200, b'ready', 'text/plain; charset=utf-8')
            return
        self.log_event('warning', f'unknown path {self.path}')
        self.send_error(404)

    def do_POST(self):
        if self.path not in ('/todos', '/todos/'):
            self.log_event('warning', f'unknown path {self.path}')
            self.send_error(404)
            return
        length = int(self.headers.get('Content-Length') or 0)
        if length > MAX_BODY_BYTES:
            self.log_event('warning', f'rejected a request body of {length} bytes')
            self.send_error(413, 'Request body is too large')
            return
        raw = self.rfile.read(length) if length else b''
        try:
            content = parse_body(self.headers.get('Content-Type'), raw)
        except (ValueError, json.JSONDecodeError) as error:
            self.log_event('warning', f'rejected a malformed request: {error}')
            self.send_error(400, 'Malformed request body')
            return
        try:
            created = self.server.store.add(content)
        except TodoTooLong:
            self.log_event('warning',
                           f'rejected a todo of {len(content.strip())} characters, '
                           f'the limit is {MAX_LENGTH}')
            self.send_error(400, f'A todo must be at most {MAX_LENGTH} characters')
            return
        except EmptyTodo:
            self.log_event('warning', 'rejected an empty todo')
            self.send_error(400, 'A todo must not be empty')
            return
        self.log_event('info', f'created todo: {created}')
        events.publish('created', created)
        self.respond(201, json.dumps({'todo': created}).encode('utf-8'), 'application/json')

    def do_PUT(self):
        parts = self.path.strip('/').split('/')
        if len(parts) != 2 or parts[0] != 'todos' or not parts[1].isdigit():
            self.send_error(404)
            return
        todo_id = int(parts[1])
        if not self.server.store.mark_done(todo_id):
            self.send_error(404, 'Todo not found')
            return
        self.log_event('info', f'marked todo {todo_id} done')
        events.publish('updated', f'todo {todo_id} done')
        self.respond(200, json.dumps({'id': todo_id, 'done': True}).encode('utf-8'),
                     'application/json')

    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_event(self, level, message):
        print(f'{level.upper()} {self.command} {self.path} - {message}', flush=True)

    def log_message(self, format, *args):
        print('REQUEST %s - %s' % (self.address_string(), format % args), flush=True)


class TodoServer(ThreadingHTTPServer):
    def __init__(self, address, store=None):
        super().__init__(address, Handler)
        self.store = MemoryTodoStore() if store is None else store


def main():
    port = int(os.environ.get('PORT', '3000'))
    store = PostgresTodoStore()
    store.initialise()
    with TodoServer(('0.0.0.0', port), store) as server:
        print(f'Server started in port {server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
