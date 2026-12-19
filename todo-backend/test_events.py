import json
import unittest
from unittest.mock import MagicMock, patch

import events


class NatsUrlTest(unittest.TestCase):
    def test_host_and_port(self):
        self.assertEqual(events.parse_nats_url('nats://my-nats.nats:4222'), ('my-nats.nats', 4222))

    def test_default_port(self):
        self.assertEqual(events.parse_nats_url('nats://host'), ('host', 4222))

    def test_strips_credentials(self):
        self.assertEqual(events.parse_nats_url('nats://user:pass@host:4333'), ('host', 4333))


class FrameTest(unittest.TestCase):
    def test_pub_frame_declares_correct_byte_length(self):
        frame = events.pub_frame('todos.events', b'hello')
        self.assertIn(b'PUB todos.events 5\r\nhello\r\n', frame)
        self.assertTrue(frame.startswith(b'CONNECT '))
        self.assertTrue(frame.rstrip().endswith(b'PING'))

    def test_event_payload_shape(self):
        self.assertEqual(json.loads(events.event_payload('created', 'buy milk')),
                         {'action': 'created', 'todo': 'buy milk'})


class PublishTest(unittest.TestCase):
    def test_no_url_is_a_noop(self):
        self.assertFalse(events.publish('created', 'x', url=''))

    def test_sender_receives_the_frame(self):
        captured = {}
        ok = events.publish('created', 'buy milk', url='nats://h:4222',
                            sender=lambda u, f: captured.update(url=u, frame=f) or True)
        self.assertTrue(ok)
        self.assertEqual(captured['url'], 'nats://h:4222')
        self.assertIn(b'PUB todos.events', captured['frame'])
        self.assertIn(b'buy milk', captured['frame'])

    @patch('events.socket.create_connection')
    def test_waits_for_broker_pong_before_closing(self, connect):
        connection = MagicMock()
        connection.recv.side_effect = [b'INFO {}\r\n', b'+OK\r\n', b'PONG\r\n']
        connect.return_value.__enter__.return_value = connection
        self.assertTrue(events.publish('created', 'buy milk', url='nats://broker:4222'))
        self.assertEqual(connection.recv.call_count, 3)
        connection.sendall.assert_called_once()


if __name__ == '__main__':
    unittest.main()
