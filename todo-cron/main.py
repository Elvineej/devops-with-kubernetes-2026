"""Creates a todo that reminds the user to read a random Wikipedia article."""
import os
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

RANDOM_ARTICLE_URL = os.environ.get('RANDOM_ARTICLE_URL',
                                   'https://en.wikipedia.org/wiki/Special:Random')
TODO_BACKEND_URL = os.environ.get('TODO_BACKEND_URL', 'http://todo-backend-svc/todos')
REQUEST_TIMEOUT_SECONDS = float(os.environ.get('REQUEST_TIMEOUT_SECONDS', '15'))


class KeepRedirect(HTTPRedirectHandler):
    """Stops urllib from following the redirect so the Location header can be read."""

    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


def random_article_url(url=None, timeout=None):
    """Return the article the random endpoint redirects to."""
    url = RANDOM_ARTICLE_URL if url is None else url
    timeout = REQUEST_TIMEOUT_SECONDS if timeout is None else timeout
    opener = build_opener(KeepRedirect)
    try:
        request = Request(url, headers={'User-Agent': 'DevOpsKubernetesCourse/1.0 (student exercise)'})
        with opener.open(request, timeout=timeout) as response:
            location = response.headers.get('Location')
            if location:
                return urljoin(url, location)
            raise RuntimeError(f'{url} answered {response.status} without a Location header')
    except HTTPError as error:
        location = error.headers.get('Location')
        if not location:
            raise RuntimeError(f'{url} answered {error.code} without a Location header') from error
        return urljoin(url, location)


def create_todo(content, url=None, timeout=None, sender=None):
    url = TODO_BACKEND_URL if url is None else url
    timeout = REQUEST_TIMEOUT_SECONDS if timeout is None else timeout
    if sender is not None:
        return sender(url, content)
    request = Request(url, data=urlencode({'todo': content}).encode('utf-8'),
                      headers={'Content-Type': 'application/x-www-form-urlencoded'},
                      method='POST')
    with urlopen(request, timeout=timeout) as response:
        return response.status


def main():
    article = random_article_url()
    content = f'Read {article}'
    status = create_todo(content)
    print(f'Created todo "{content}" (HTTP {status})', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
