import json
import unittest

import broadcaster
import main


class ParseEventTest(unittest.TestCase):
    def test_parses_action_and_todo(self):
        self.assertEqual(broadcaster.parse_event(b'{"action":"created","todo":"buy milk"}'),
                         ('created', 'buy milk'))

    def test_defaults_action_to_updated(self):
        self.assertEqual(broadcaster.parse_event(b'{"todo":"x"}'), ('updated', 'x'))

    def test_rejects_missing_todo(self):
        with self.assertRaises(ValueError):
            broadcaster.parse_event(b'{"action":"created"}')

    def test_rejects_non_object(self):
        with self.assertRaises(ValueError):
            broadcaster.parse_event(b'["not", "an", "object"]')


class PayloadTest(unittest.TestCase):
    def test_generic_payload_shape(self):
        self.assertEqual(broadcaster.chat_payload('created', 'buy milk'),
                         {'user': 'bot', 'message': 'A todo was created: buy milk'})

    def test_unknown_action_is_described_as_changed(self):
        self.assertEqual(broadcaster.chat_payload('frobnicated', 'x')['message'],
                         'A todo was changed: x')


class ForwardingTest(unittest.TestCase):
    def test_handle_message_forwards_parsed_event(self):
        sent = []
        forwarded = main.handle_message(b'{"action":"created","todo":"buy milk"}',
                                        url='http://hook', sender=lambda u, b: sent.append((u, b)))
        self.assertTrue(forwarded)
        self.assertEqual(sent[0][0], 'http://hook')
        self.assertEqual(json.loads(sent[0][1]),
                         {'user': 'bot', 'message': 'A todo was created: buy milk'})

    def test_malformed_message_is_dropped_not_forwarded(self):
        sent = []
        forwarded = main.handle_message(b'not json', url='http://hook',
                                        sender=lambda u, b: sent.append(b))
        self.assertFalse(forwarded)
        self.assertEqual(sent, [])


if __name__ == '__main__':
    unittest.main()
