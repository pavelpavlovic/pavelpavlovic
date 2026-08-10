"""Session tests: token caching, re-login, and the device id."""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'plugin.video.webshare.cz'))

from resources.lib.api import NotLoggedIn  # noqa: E402
from resources.lib.session import Session  # noqa: E402


class StubApi(object):
    """Counts logins and can be told to reject the next token."""

    def __init__(self):
        self.logins = 0
        self.reject_tokens = set()
        self.search_calls = []
        self.clock = 1_700_000_000

    def now(self):
        return self.clock

    def login(self, username, password, keep_logged_in=True):
        self.logins += 1
        return 'token-%d' % self.logins

    def logout(self, token):
        pass

    def search(self, token, what, **kwargs):
        self.search_calls.append((token, what))
        if token in self.reject_tokens:
            raise NotLoggedIn('Bad token', 'NOT_LOGGED_IN')
        return {'total': 0, 'files': []}

    def user_data(self, token):
        if token in self.reject_tokens:
            raise NotLoggedIn('Bad token', 'NOT_LOGGED_IN')
        return {'username': 'karel', 'vip': True}


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.profile = tempfile.mkdtemp()
        self.api = StubApi()
        self.credentials = ('karel', 'heslo')

    def tearDown(self):
        shutil.rmtree(self.profile, ignore_errors=True)

    def make(self):
        return Session(self.profile, lambda: self.credentials, api=self.api)

    def test_token_is_cached_across_instances(self):
        self.assertEqual(self.make().token(), 'token-1')
        self.assertEqual(self.make().token(), 'token-1')
        self.assertEqual(self.api.logins, 1)

    def test_missing_credentials_raise_before_any_request(self):
        self.credentials = ('', '')
        with self.assertRaises(NotLoggedIn):
            self.make().token()
        self.assertEqual(self.api.logins, 0)

    def test_changing_the_username_forces_a_new_login(self):
        self.assertEqual(self.make().token(), 'token-1')
        self.credentials = ('jana', 'heslo')
        self.assertEqual(self.make().token(), 'token-2')

    def test_expired_token_triggers_exactly_one_retry(self):
        session = self.make()
        self.api.reject_tokens.add('token-1')

        session.call('search', 'film')

        self.assertEqual(self.api.logins, 2)
        self.assertEqual([token for token, _ in self.api.search_calls],
                         ['token-1', 'token-2'])

    def test_a_second_rejection_is_not_retried_forever(self):
        session = self.make()
        self.api.reject_tokens.update({'token-1', 'token-2'})
        with self.assertRaises(NotLoggedIn):
            session.call('search', 'film')
        self.assertEqual(self.api.logins, 2)

    def test_stale_token_is_refreshed_on_age(self):
        self.assertEqual(self.make().token(), 'token-1')
        self.api.clock += 60 * 60 * 24 * 30
        self.assertEqual(self.make().token(), 'token-2')

    def test_device_uuid_is_stable_and_resettable(self):
        session = self.make()
        first = session.device_uuid
        self.assertEqual(first, self.make().device_uuid)

        second = session.reset_device_uuid()
        self.assertNotEqual(first, second)
        self.assertEqual(second, self.make().device_uuid)

    def test_corrupt_state_file_does_not_break_startup(self):
        with open(os.path.join(self.profile, 'session.json'), 'w',
                  encoding='utf-8') as handle:
            handle.write('{not json at all')
        self.assertEqual(self.make().token(), 'token-1')

    def test_logout_clears_the_cached_token(self):
        session = self.make()
        session.token()
        session.device_uuid  # created lazily; make sure it exists to be kept
        session.logout()
        with open(os.path.join(self.profile, 'session.json'),
                  encoding='utf-8') as handle:
            state = json.load(handle)
        self.assertNotIn('token', state)
        # The device id survives a logout; it is not a credential.
        self.assertIn('device_uuid', state)


if __name__ == '__main__':
    unittest.main()
