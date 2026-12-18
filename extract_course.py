from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent
BASE = 'https://courses.mooc.fi'

class CourseParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ignored = 0
        self.parts = []
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'svg', 'noscript'):
            self.ignored += 1
        if tag == 'a' and not self.ignored:
            href = dict(attrs).get('href', '')
            if '/devops-with-kubernetes-2026' in href and not href.startswith(('/login', '/signup')):
                self.links.add(urljoin(BASE, href))

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'svg', 'noscript') and self.ignored:
            self.ignored -= 1

    def handle_data(self, data):
        if not self.ignored and data.strip():
            self.parts.append(data.strip())

if __name__ == '__main__':
    links = set()
    for source in sorted(ROOT.glob('course-*.html')):
        parser = CourseParser()
        parser.feed(source.read_text(encoding='utf-8'))
        destination = source.with_suffix('.clean.txt')
        destination.write_text('\n'.join(parser.parts), encoding='utf-8')
        links.update(parser.links)
        print(f'{source.name}: {len(parser.parts)} text fragments, {len(parser.links)} links')
    (ROOT / 'COURSE_URLS.txt').write_text('\n'.join(sorted(links)), encoding='utf-8')
    print(f'Total unique links: {len(links)}')
