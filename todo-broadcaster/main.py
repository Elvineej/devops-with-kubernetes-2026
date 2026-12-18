"""Broadcaster: forwards todo events from NATS to an external chat service.

Subscribes with a NATS queue group so that when the broadcaster is scaled to
several replicas each message is delivered to exactly one of them — no
duplicates. A missing message (e.g. a replica restarting) is acceptable per
the exercise; a duplicate is not, which the queue group prevents.
"""
import asyncio
import os
import urllib.request

import broadcaster

NATS_URL = os.environ.get('NATS_URL', 'nats://my-nats.nats:4222')
SUBJECT = os.environ.get('NATS_SUBJECT', 'todos.events')
QUEUE_GROUP = os.environ.get('NATS_QUEUE_GROUP', 'broadcaster')
WEBHOOK_URL = os.environ.get('GENERIC_WEBHOOK_URL', '')
REQUEST_TIMEOUT_SECONDS = float(os.environ.get('REQUEST_TIMEOUT_SECONDS', '10'))


def forward(body, url=None, sender=None):
    """POST the payload to the external service. `sender` is for tests."""
    url = WEBHOOK_URL if url is None else url
    if sender is not None:
        return sender(url, body)
    if not url:
        print('GENERIC_WEBHOOK_URL is not set; dropping message', flush=True)
        return None
    request = urllib.request.Request(url, data=body,
                                     headers={'Content-Type': 'application/json'},
                                     method='POST')
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return response.status


def handle_message(raw, url=None, sender=None):
    """Parse one NATS message and forward it; returns True if forwarded."""
    try:
        action, todo = broadcaster.parse_event(raw)
    except ValueError as error:
        print(f'dropping malformed event: {error}', flush=True)
        return False
    forward(broadcaster.payload_bytes(action, todo), url=url, sender=sender)
    print(f'forwarded: a todo was {action}: {todo}', flush=True)
    return True


async def run():
    import nats  # imported lazily so the unit tests need no broker/client
    connection = await nats.connect(NATS_URL)
    print(f'connected to NATS at {NATS_URL}, queue group {QUEUE_GROUP}', flush=True)

    async def on_message(message):
        handle_message(message.data)

    await connection.subscribe(SUBJECT, queue=QUEUE_GROUP, cb=on_message)
    print(f'subscribed to {SUBJECT}', flush=True)
    while True:
        await asyncio.sleep(3600)


if __name__ == '__main__':
    asyncio.run(run())
