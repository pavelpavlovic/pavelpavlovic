"""JsonList behaviour: ordering, de-duplication, and damage tolerance."""

import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'plugin.video.webshare.cz'))

from resources.lib.store import JsonList  # noqa: E402


class JsonListTest(unittest.TestCase):
    def setUp(self):
        self.profile = tempfile.mkdtemp()
        self.store = JsonList(self.profile, 'searches.json', 'query', limit=3)

    def tearDown(self):
        shutil.rmtree(self.profile, ignore_errors=True)

    def test_missing_file_reads_as_empty(self):
        self.assertEqual(self.store.all(), [])

    def test_newest_entry_comes_first(self):
        self.store.add({'query': 'a'})
        self.store.add({'query': 'b'})
        self.assertEqual([item['query'] for item in self.store.all()], ['b', 'a'])

    def test_repeating_a_search_moves_it_up_without_duplicating(self):
        for query in ('a', 'b', 'a'):
            self.store.add({'query': query})
        self.assertEqual([item['query'] for item in self.store.all()], ['a', 'b'])

    def test_limit_is_enforced(self):
        for query in ('a', 'b', 'c', 'd'):
            self.store.add({'query': query})
        self.assertEqual([item['query'] for item in self.store.all()],
                         ['d', 'c', 'b'])

    def test_entry_without_the_key_is_ignored(self):
        self.store.add({'nope': 'x'})
        self.assertEqual(self.store.all(), [])

    def test_remove_and_contains(self):
        self.store.add({'query': 'a'})
        self.assertTrue(self.store.contains('a'))
        self.store.remove('a')
        self.assertFalse(self.store.contains('a'))

    def test_corrupt_file_reads_as_empty_and_is_recoverable(self):
        with open(os.path.join(self.profile, 'searches.json'), 'w',
                  encoding='utf-8') as handle:
            handle.write('[[[')
        self.assertEqual(self.store.all(), [])
        self.store.add({'query': 'a'})
        self.assertEqual([item['query'] for item in self.store.all()], ['a'])

    def test_unicode_survives_a_round_trip(self):
        self.store.add({'query': 'žluťoučký kůň'})
        self.assertEqual(self.store.all()[0]['query'], 'žluťoučký kůň')


if __name__ == '__main__':
    unittest.main()
