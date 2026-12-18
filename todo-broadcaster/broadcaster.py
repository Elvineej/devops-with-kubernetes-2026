"""Pure logic for the broadcaster: turn a todo event into a chat payload."""
import json


def parse_event(raw):
    """Parse a NATS message body into a (action, todo) pair.

    Accepts JSON like {"action": "created", "todo": "buy milk"}; unknown or
    malformed input raises ValueError so the caller can drop the message.
    """
    document = json.loads(raw.decode('utf-8') if isinstance(raw, (bytes, bytearray)) else raw)
    if not isinstance(document, dict):
        raise ValueError('event must be a JSON object')
    action = document.get('action', 'updated')
    todo = document.get('todo')
    if not todo:
        raise ValueError('event has no todo')
    return action, str(todo)


def chat_payload(action, todo):
    """The generic external-service payload (user + message)."""
    verb = {'created': 'created', 'updated': 'updated', 'deleted': 'deleted'}.get(action, 'changed')
    return {'user': 'bot', 'message': f'A todo was {verb}: {todo}'}


def payload_bytes(action, todo):
    return json.dumps(chat_payload(action, todo)).encode('utf-8')
