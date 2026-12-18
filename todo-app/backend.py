"""Client for the todo backend service."""
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BACKEND_URL = os.environ.get('TODO_BACKEND_URL', 'http://todo-backend-svc/todos')
REQUEST_TIMEOUT_SECONDS = float(os.environ.get('REQUEST_TIMEOUT_SECONDS', '5'))


class BackendUnavailable(RuntimeError):
    """The backend could not be reached."""


class TodoRejected(ValueError):
    """The backend refused the todo."""


def list_todos(url=None, opener=None):
    url = BACKEND_URL if url is None else url
    try:
        if opener is None:
            with urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                payload = response.read().decode('utf-8')
        else:
            payload = opener(url)
        document = json.loads(payload)
    except Exception as error:  # noqa: BLE001 - reported to the page
        raise BackendUnavailable(str(error)) from error
    todos = document.get('todos', [])
    return [str(todo) for todo in todos]


def create_todo(content, url=None, sender=None):
    url = BACKEND_URL if url is None else url
    data = urlencode({'todo': content}).encode('utf-8')
    request = Request(url, data=data,
                      headers={'Content-Type': 'application/x-www-form-urlencoded'},
                      method='POST')
    try:
        if sender is None:
            with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return response.status
        return sender(url, content)
    except Exception as error:  # noqa: BLE001 - distinguished below
        code = getattr(error, 'code', None)
        if code is not None and 400 <= code < 500:
            raise TodoRejected(str(error)) from error
        raise BackendUnavailable(str(error)) from error


def list_items(url=None):
    url = BACKEND_URL if url is None else url
    try:
        with urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            document = json.loads(response.read().decode('utf-8'))
    except Exception as error:
        raise BackendUnavailable(str(error)) from error
    if 'items' in document:
        return document['items']
    return document.get('todos', [])


def mark_done(todo_id, url=None):
    url = BACKEND_URL if url is None else url
    request = Request(f"{url.rstrip('/')}/{todo_id}", data=b'', method='PUT')
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return response.status
    except Exception as error:
        if getattr(error, 'code', None) == 404:
            raise TodoRejected(str(error)) from error
        raise BackendUnavailable(str(error)) from error
