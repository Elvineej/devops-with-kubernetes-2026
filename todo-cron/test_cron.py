import json
import unittest
from email.message import Message
from urllib.error import HTTPError

import main


def headers(location=None):
    message = Message()
    if location is not None:
        message['Location'] = location
    return message


class FakeResponse:
    def __init__(self, status, location=None):
        self.status = status
        self.headers = headers(location)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class RandomArticleTest(unittest.TestCase):
    def test_reads_the_location_header_from_a_redirect(self):
        article = 'https://en.wikipedia.org/wiki/Kubernetes'
        error = HTTPError('https://en.wikipedia.org/wiki/Special:Random', 302, 'Found',
                          headers(article), None)
        opener = type('Opener', (), {'open': lambda self, url, timeout=None: (_ for _ in ()).throw(error)})()
        main.build_opener = lambda *args: opener
        self.addCleanup(lambda: setattr(main, 'build_opener', original_build_opener))
        self.assertEqual(main.random_article_url(), article)

    def test_reads_the_location_header_from_a_direct_response(self):
        article = 'https://en.wikipedia.org/wiki/Helm'
        opener = type('Opener', (), {'open': lambda self, url, timeout=None: FakeResponse(302, article)})()
        main.build_opener = lambda *args: opener
        self.addCleanup(lambda: setattr(main, 'build_opener', original_build_opener))
        self.assertEqual(main.random_article_url(), article)

    def test_normalizes_protocol_relative_redirect(self):
        error = HTTPError('https://en.wikipedia.org/wiki/Special:Random', 302, 'Found',
                          headers('//en.wikipedia.org/wiki/Kubernetes'), None)
        opener = type('Opener', (), {'open': lambda self, url, timeout=None: (_ for _ in ()).throw(error)})()
        main.build_opener = lambda *args: opener
        self.addCleanup(lambda: setattr(main, 'build_opener', original_build_opener))
        self.assertEqual(main.random_article_url(), 'https://en.wikipedia.org/wiki/Kubernetes')

    def test_missing_location_header_is_an_error(self):
        opener = type('Opener', (), {'open': lambda self, url, timeout=None: FakeResponse(200)})()
        main.build_opener = lambda *args: opener
        self.addCleanup(lambda: setattr(main, 'build_opener', original_build_opener))
        with self.assertRaises(RuntimeError):
            main.random_article_url()


class CreateTodoTest(unittest.TestCase):
    def test_sends_the_todo_to_the_backend(self):
        seen = []
        main.create_todo('Read https://en.wikipedia.org/wiki/Kubernetes',
                         'http://backend/todos', 5,
                         lambda url, content: seen.append((url, content)) or 201)
        self.assertEqual(seen, [('http://backend/todos',
                                 'Read https://en.wikipedia.org/wiki/Kubernetes')])


class MainTest(unittest.TestCase):
    def test_creates_a_read_todo_within_the_length_limit(self):
        article = 'https://en.wikipedia.org/wiki/Stateful_set'
        created = []
        main.random_article_url = lambda url=None, timeout=None: article
        main.create_todo = lambda content, url=None, timeout=None, sender=None: created.append(content) or 201
        self.addCleanup(lambda: (setattr(main, 'random_article_url', original_random),
                                 setattr(main, 'create_todo', original_create)))
        self.assertEqual(main.main(), 0)
        self.assertEqual(created, [f'Read {article}'])
        self.assertLessEqual(len(created[0]), 140)


original_build_opener = main.build_opener
original_random = main.random_article_url
original_create = main.create_todo

if __name__ == '__main__':
    unittest.main()
