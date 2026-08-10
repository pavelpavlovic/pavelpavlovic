"""End-to-end navigation tests running against stubbed xbmc modules."""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'plugin.video.webshare.cz'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))

import kodistub  # noqa: E402

PROFILE = tempfile.mkdtemp()
RECORDER = kodistub.install(PROFILE)

from resources.lib import router as router_module  # noqa: E402
from resources.lib.api import NotLoggedIn, WebshareError  # noqa: E402

BASE_URL = 'plugin://plugin.video.webshare.cz/'

FILES = [
    {'ident': 'abc123', 'name': 'Film 2024.mkv', 'size': 2147483648,
     'img': 'https://img/1.jpg', 'positive_votes': 5, 'negative_votes': 0,
     'password': False, 'protected': False},
    {'ident': 'def456', 'name': 'Serial S01E01.mp4', 'size': 734003200,
     'img': '', 'positive_votes': 0, 'negative_votes': 0,
     'password': True, 'protected': False},
]


class StubSession(object):
    """Stands in for Session; records calls and can be made to fail."""

    instances = []

    def __init__(self, profile_dir, credentials, logger=None, api=None):
        self.profile_dir = profile_dir
        self.calls = []
        self.device_uuid = 'stable-uuid'
        self.raises = None
        self.link = 'https://dl.example/movie.mkv'
        self.total = len(FILES)
        self.api = self
        StubSession.instances.append(self)

    # -- Session surface used by the router ---------------------------------
    def call(self, method, *args, **kwargs):
        self.calls.append((method, args, kwargs))
        if self.raises:
            raise self.raises
        if method == 'search':
            return {'total': self.total, 'files': FILES}
        if method == 'history':
            return {'total': len(FILES), 'files': FILES}
        if method == 'file_link':
            return self.link
        if method == 'file_info':
            return {'name': 'Film 2024.mkv', 'size': 2147483648,
                    'width': 1920, 'height': 1080, 'format': 'mkv',
                    'fps': '23.976', 'length': 5400}
        if method == 'user_data':
            return {'username': 'karel', 'vip': True,
                    'vip_until': '2027-01-01', 'files': 3, 'bytes': 1024}
        raise AssertionError('unexpected call %r' % method)

    def account(self):
        return self.call('user_data')

    def reset_device_uuid(self):
        self.calls.append(('reset_device_uuid', (), {}))
        return 'new-uuid'

    def check(self):
        return True, 'karel'

    # -- api surface --------------------------------------------------------
    def hash_file_password(self, ident, password):
        self.calls.append(('hash_file_password', (ident, password), {}))
        return 'hashed-' + password


def make_router(params, keys=(), **session_attrs):
    """Build a Router with a fresh recorder and a pre-loaded fake keyboard."""
    RECORDER.reset()
    RECORDER.keyboard_answers.extend(keys)
    StubSession.instances.clear()
    kodistub.Addon.SETTINGS.setdefault('username', 'karel')
    kodistub.Addon.SETTINGS.setdefault('password', 'heslo')
    router = router_module.Router(BASE_URL, 1, params)
    for key, value in session_attrs.items():
        setattr(router.session, key, value)
    return router


def dispatch(params=None, keys=(), **session_attrs):
    router = make_router(params or {}, keys, **session_attrs)
    router.dispatch()
    return router.session



class RouterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._real_session = router_module.Session
        router_module.Session = StubSession

    @classmethod
    def tearDownClass(cls):
        router_module.Session = cls._real_session
        shutil.rmtree(PROFILE, ignore_errors=True)

    def setUp(self):
        # Settings and the on-disk lists must not leak between tests.
        kodistub.Addon.SETTINGS.clear()
        for name in ('searches.json', 'favourites.json', 'session.json'):
            try:
                os.remove(os.path.join(PROFILE, name))
            except OSError:
                pass

    # ------------------------------------------------------------------ root

    def test_root_lists_the_main_menu(self):
        dispatch()
        self.assertEqual(len(RECORDER.directory_items), 6)
        self.assertTrue(all(folder for _, _, folder in RECORDER.directory_items))
        self.assertEqual(RECORDER.ended, [True])

    def test_unknown_action_falls_back_to_root(self):
        dispatch({'action': 'does-not-exist'})
        self.assertEqual(len(RECORDER.directory_items), 6)

    # ---------------------------------------------------------------- search

    def test_search_prompts_and_renders_results(self):
        session = dispatch({'action': 'search'}, keys=['film'])

        self.assertEqual(session.calls[0][0], 'search')
        self.assertEqual(session.calls[0][1], ('film',))
        label = RECORDER.directory_items[0][1].label
        self.assertIn('Film 2024.mkv', label)
        self.assertIn('2.00 GB', label)

    def test_cancelling_the_keyboard_makes_no_api_call(self):
        session = dispatch({'action': 'search'})
        self.assertEqual(session.calls, [])
        self.assertEqual(RECORDER.ended, [False])

    def test_search_is_remembered_and_replayable(self):
        dispatch({'action': 'search'}, keys=['šílený film'])

        dispatch({'action': 'searches'})
        labels = [item.label for _, item, _ in RECORDER.directory_items]
        self.assertIn('šílený film', labels)

    def test_results_are_playable_leaf_items(self):
        dispatch({'action': 'results', 'query': 'film'})
        url, item, is_folder = RECORDER.directory_items[0]
        self.assertFalse(is_folder)
        self.assertEqual(item.properties.get('IsPlayable'), 'true')
        self.assertIn('action=play', url)
        self.assertIn('ident=abc123', url)

    def test_next_page_is_offered_while_results_remain(self):
        kodistub.Addon.SETTINGS['page_size'] = '10'
        dispatch({'action': 'results', 'query': 'film'}, total=137)

        url, item, is_folder = RECORDER.directory_items[-1]
        self.assertTrue(is_folder)
        self.assertIn('offset=10', url)
        self.assertIn('page 2 of 14', item.label)

    def test_last_page_has_no_next_page_item(self):
        dispatch({'action': 'results', 'query': 'film'}, total=2)

        self.assertTrue(all('action=play' in url
                            for url, _, _ in RECORDER.directory_items))

    def test_empty_result_ends_the_directory_successfully(self):
        router = make_router({'action': 'results', 'query': 'x'})
        router.session.call = lambda *a, **k: {'total': 0, 'files': []}
        router.dispatch()

        self.assertEqual(RECORDER.ended, [True])
        self.assertEqual(RECORDER.directory_items, [])
        self.assertTrue(RECORDER.notifications)

    # ------------------------------------------------------------------ play

    def test_play_resolves_the_stream_url(self):
        session = dispatch({'action': 'play', 'ident': 'abc123',
                            'name': 'Film 2024.mkv'})

        method, args, kwargs = session.calls[0]
        self.assertEqual((method, args), ('file_link', ('abc123',)))
        self.assertEqual(kwargs['download_type'], 'video_stream')
        self.assertEqual(kwargs['device_uuid'], 'stable-uuid')
        self.assertIsNone(kwargs['password'])
        self.assertEqual(RECORDER.resolved,
                         [(True, 'https://dl.example/movie.mkv')])

    def test_force_download_setting_switches_the_link_type(self):
        kodistub.Addon.SETTINGS['force_download_link'] = 'true'
        session = dispatch({'action': 'play', 'ident': 'abc123', 'name': 'x'})
        self.assertEqual(session.calls[0][2]['download_type'], 'file_download')

    def test_protected_file_asks_for_a_password_and_hashes_it(self):
        session = dispatch({'action': 'play', 'ident': 'def456', 'name': 'x',
                            'protected': '1'}, keys=['tajne'])

        self.assertEqual(session.calls[0][0], 'hash_file_password')
        self.assertEqual(session.calls[1][2]['password'], 'hashed-tajne')
        self.assertEqual(RECORDER.resolved,
                         [(True, 'https://dl.example/movie.mkv')])

    def test_cancelling_the_password_prompt_fails_playback_cleanly(self):
        session = dispatch({'action': 'play', 'ident': 'def456', 'name': 'x',
                            'protected': '1'})
        self.assertEqual(session.calls, [])
        self.assertEqual(RECORDER.resolved, [(False, '')])

    def test_play_without_ident_does_not_hang_the_player(self):
        dispatch({'action': 'play'})
        self.assertEqual(RECORDER.resolved, [(False, '')])

    # ---------------------------------------------------------------- errors

    def test_missing_credentials_open_the_settings_dialog(self):
        dispatch({'action': 'results', 'query': 'film'},
                 raises=NotLoggedIn('No credentials configured'))

        self.assertEqual(RECORDER.ended, [False])
        self.assertTrue(RECORDER.notifications)

    def test_api_failure_is_reported_and_does_not_escape(self):
        dispatch({'action': 'results', 'query': 'film'},
                 raises=WebshareError('File not found', 'FILE_FATAL_1'))

        self.assertEqual(RECORDER.ended, [False])
        _, message, icon = RECORDER.notifications[0]
        self.assertIn('File not found', message)
        self.assertEqual(icon, kodistub.NOTIFICATION_ERROR)

    def test_playback_failure_resolves_false_instead_of_ending_a_directory(self):
        dispatch({'action': 'play', 'ident': 'abc123'},
                 raises=WebshareError('File not found'))

        self.assertEqual(RECORDER.resolved, [(False, '')])
        self.assertEqual(RECORDER.ended, [])

    # ------------------------------------------------------------ favourites

    def test_favourites_round_trip(self):
        dispatch({'action': 'favourite', 'ident': 'abc123',
                  'name': 'Film 2024.mkv', 'size': '2147483648',
                  'img': 'https://img/1.jpg'})

        dispatch({'action': 'favourites'})
        self.assertIn('Film 2024.mkv', RECORDER.directory_items[0][1].label)

        dispatch({'action': 'unfavourite', 'ident': 'abc123'})
        dispatch({'action': 'favourites'})
        self.assertEqual(RECORDER.directory_items, [])

    def test_info_tag_title_has_no_colour_markup(self):
        dispatch({'action': 'results', 'query': 'film'})
        _, item, _ = RECORDER.directory_items[0]
        self.assertIn('COLOR', item.label)
        self.assertEqual(item.info['title'], 'Film 2024.mkv')

    def test_context_menu_offers_info_and_favourite(self):
        dispatch({'action': 'results', 'query': 'film'})
        _, item, _ = RECORDER.directory_items[0]
        actions = ' '.join(command for _, command in item.context)
        self.assertIn('action=fileinfo', actions)
        self.assertIn('action=favourite', actions)

    def test_favourites_list_offers_removal_not_addition(self):
        dispatch({'action': 'favourite', 'ident': 'abc123', 'name': 'Film'})
        dispatch({'action': 'favourites'})
        actions = ' '.join(command for _, command
                           in RECORDER.directory_items[0][1].context)
        self.assertIn('action=unfavourite', actions)

    # ------------------------------------------------------------- webshare

    def test_watch_history_lists_files(self):
        session = dispatch({'action': 'wshistory'})
        self.assertEqual(session.calls[0][0], 'history')
        self.assertEqual(len(RECORDER.directory_items), 2)

    # ------------------------------------------------------------------ misc

    def test_account_dialog_reports_vip(self):
        dispatch({'action': 'account'})
        _, message = RECORDER.dialogs[0]
        self.assertIn('karel', message)
        self.assertIn('2027-01-01', message)

    def test_file_info_dialog(self):
        dispatch({'action': 'fileinfo', 'ident': 'abc123'})
        _, message = RECORDER.dialogs[0]
        self.assertIn('1920x1080', message)
        self.assertIn('90:00', message)

    def test_reset_uuid_notifies(self):
        session = dispatch({'action': 'reset_uuid'})
        self.assertEqual(session.calls[0][0], 'reset_device_uuid')
        self.assertTrue(RECORDER.notifications)

    def test_page_size_is_clamped_to_a_sane_range(self):
        kodistub.Addon.SETTINGS.update({'username': 'k', 'password': 'p',
                                        'page_size': '9999'})
        self.assertEqual(router_module.Router(BASE_URL, 1, {}).page_size, 200)

        kodistub.Addon.SETTINGS['page_size'] = 'nonsense'
        self.assertEqual(router_module.Router(BASE_URL, 1, {}).page_size, 50)

    def test_invalid_category_and_sort_fall_back(self):
        kodistub.Addon.SETTINGS.update({'username': 'k', 'password': 'p',
                                        'category': 'bogus', 'sort': 'bogus'})
        router = router_module.Router(BASE_URL, 1, {})
        self.assertEqual(router.category, 'video')
        self.assertEqual(router.sort, 'recent')


if __name__ == '__main__':
    unittest.main()
