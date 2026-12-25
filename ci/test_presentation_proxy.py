"""The bundled Nginx gives AI slides more time and larger uploads than other API requests."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
NGINX = (ROOT / 'docker/nginx/nginx.conf').read_text()
TEMPLATE = 'location ~* ^/api/presentation/([a-zA-Z0-9_-]+)/template$ {'
SLIDES = 'location ~ ^/api/presentation/ {'


def block(text, opening):
    """Return the body of the block that `opening` starts, matching nested braces."""
    start = text.index(opening) + len(opening)
    depth = 1
    for index in range(start, len(text)):
        depth += {'{': 1, '}': -1}.get(text[index], 0)
        if depth == 0:
            return text[start:index]
    raise ValueError('unterminated block: ' + opening)


class PresentationProxyTests(unittest.TestCase):
    def setUp(self):
        self.api = block(NGINX, 'location /api {')

    def test_nginx_waits_as_long_as_cloud_works_on_slides(self):
        # Cloud needs up to 1,300 seconds; without the directive nginx ends the request after 60.
        for opening in (TEMPLATE, SLIDES):
            with self.subTest(location=opening):
                self.assertEqual(self.api.count(opening), 1)
                location = block(self.api, opening)
                self.assertIn('proxy_pass $appflowy_cloud_backend;', location)
                self.assertIn('proxy_read_timeout 1320s;', location)

    def test_cloud_decides_about_the_size_of_a_template(self):
        template = block(self.api, TEMPLATE)
        self.assertIn('client_max_body_size 0;', template)
        self.assertIn('proxy_request_buffering off;', template)
        # Everything else about slides keeps the limit of the server.
        self.assertNotIn('client_max_body_size', block(self.api, SLIDES))

    def test_the_template_section_is_the_one_that_nginx_takes(self):
        # Nginx takes the first regular expression that matches, and a ^~ prefix before any.
        self.assertLess(self.api.index(TEMPLATE), self.api.index(SLIDES))
        self.assertNotRegex(NGINX, r'location (\^~|=) /api/presentation')

    def test_cloud_still_learns_who_asked(self):
        # A proxy_set_header here would drop every header that the /api section sets.
        for opening in (TEMPLATE, SLIDES):
            with self.subTest(location=opening):
                self.assertNotIn('proxy_set_header', block(self.api, opening))
        for header in ('X-Request-Id', 'Host', 'X-Forwarded-For'):
            self.assertRegex(self.api, r'(?m)^            proxy_set_header ' + re.escape(header) + ' ')


if __name__ == '__main__':
    unittest.main()
