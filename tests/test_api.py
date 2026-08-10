"""API client tests driven by canned XML -- no network, no Kodi."""

import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'plugin.video.webshare.cz'))

from resources.lib.api import Api, NotLoggedIn, WebshareError  # noqa: E402
from resources.lib.md5crypt import md5crypt  # noqa: E402


class FakeApi(Api):
    """Replaces the HTTP layer with a scripted list of responses."""

    def __init__(self, responses):
        super().__init__()
        self.responses = responses
        self.calls = []

    def _post(self, endpoint, data):
        self.calls.append((endpoint, dict(data)))
        body = self.responses[endpoint]
        if isinstance(body, list):
            body = body.pop(0)
        if isinstance(body, Exception):
            raise body
        import xml.etree.ElementTree as ET
        root = ET.fromstring(body)
        status = root.findtext('status', '').strip()
        if status != 'OK':
            code = (root.findtext('code') or '').strip()
            message = (root.findtext('message') or 'Unknown error').strip()
            if code.startswith(('LOGIN_FATAL', 'NOT_LOGGED')):
                raise NotLoggedIn(message, code)
            raise WebshareError(message, code)
        return root


OK_SALT = '<response><status>OK</status><salt>abcdefgh</salt></response>'
OK_LOGIN = '<response><status>OK</status><token>TOK123</token></response>'
FATAL = ('<response><status>FATAL</status><code>FILE_LINK_FATAL_1</code>'
         '<message>File not found</message></response>')

SEARCH = """<response>
  <status>OK</status>
  <total>137</total>
  <file>
    <ident>abc123</ident>
    <name>Film 2024 CZ.mkv</name>
    <type>video</type>
    <img>https://img.example/1.jpg</img>
    <size>2147483648</size>
    <positive_votes>12</positive_votes>
    <negative_votes>1</negative_votes>
    <password>0</password>
  </file>
  <file>
    <ident>def456</ident>
    <name>Serial S01E01.mp4</name>
    <type>video</type>
    <size>734003200</size>
    <password>1</password>
  </file>
</response>"""


class LoginTest(unittest.TestCase):
    def test_login_sends_the_derived_digest_not_the_password(self):
        api = FakeApi({'salt': OK_SALT, 'login': OK_LOGIN})
        token = api.login('karel', 'tajneheslo')

        self.assertEqual(token, 'TOK123')
        endpoint, payload = api.calls[1]
        self.assertEqual(endpoint, 'login')

        expected_password = hashlib.sha1(
            md5crypt('tajneheslo', 'abcdefgh').encode('utf-8')).hexdigest()
        expected_digest = hashlib.md5(
            ('karel:Webshare:%s' % expected_password).encode('utf-8')).hexdigest()

        self.assertEqual(payload['password'], expected_password)
        self.assertEqual(payload['digest'], expected_digest)
        self.assertEqual(payload['keep_logged_in'], '1')
        self.assertNotIn('tajneheslo', str(payload))

    def test_missing_token_is_an_error(self):
        api = FakeApi({'salt': OK_SALT,
                       'login': '<response><status>OK</status></response>'})
        with self.assertRaises(WebshareError):
            api.login('karel', 'x')


class SearchTest(unittest.TestCase):
    def test_parses_files_and_total(self):
        api = FakeApi({'search': SEARCH})
        result = api.search('TOK', 'film', offset=50, limit=25)

        self.assertEqual(result['total'], 137)
        self.assertEqual(len(result['files']), 2)

        first = result['files'][0]
        self.assertEqual(first['ident'], 'abc123')
        self.assertEqual(first['size'], 2147483648)
        self.assertFalse(first['password'])
        self.assertTrue(result['files'][1]['password'])

        _, payload = api.calls[0]
        self.assertEqual(payload['offset'], '50')
        self.assertEqual(payload['limit'], '25')
        self.assertEqual(payload['wst'], 'TOK')

    def test_unknown_sort_falls_back_to_recent(self):
        api = FakeApi({'search': SEARCH})
        api.search('TOK', 'film', sort='bogus')
        self.assertEqual(api.calls[0][1]['sort'], 'recent')


class FileLinkTest(unittest.TestCase):
    def test_sends_device_uuid_and_stream_type(self):
        api = FakeApi({'file_link':
                       '<response><status>OK</status>'
                       '<link>https://dl.example/a.mkv</link></response>'})
        link = api.file_link('TOK', 'abc123', device_uuid='uuid-1')

        self.assertEqual(link, 'https://dl.example/a.mkv')
        _, payload = api.calls[0]
        self.assertEqual(payload['download_type'], 'video_stream')
        self.assertEqual(payload['device_uuid'], 'uuid-1')
        self.assertEqual(payload['force_https'], '1')

    def test_falls_back_to_download_when_no_stream_exists(self):
        api = FakeApi({'file_link': [
            FATAL,
            '<response><status>OK</status>'
            '<link>https://dl.example/a.mkv</link></response>',
        ]})
        link = api.file_link('TOK', 'abc123')

        self.assertEqual(link, 'https://dl.example/a.mkv')
        self.assertEqual([call[1]['download_type'] for call in api.calls],
                         ['video_stream', 'file_download'])

    def test_gives_up_after_both_types_fail(self):
        api = FakeApi({'file_link': [FATAL, FATAL]})
        with self.assertRaises(WebshareError):
            api.file_link('TOK', 'abc123')
        self.assertEqual(len(api.calls), 2)

    def test_expired_token_is_not_retried_as_a_download(self):
        # NotLoggedIn must bubble up so Session can re-login instead of
        # burning the second attempt on the same dead token.
        api = FakeApi({'file_link':
                       '<response><status>FATAL</status>'
                       '<code>NOT_LOGGED_IN</code>'
                       '<message>Bad token</message></response>'})
        with self.assertRaises(NotLoggedIn):
            api.file_link('TOK', 'abc123')
        self.assertEqual(len(api.calls), 1)


if __name__ == '__main__':
    unittest.main()
