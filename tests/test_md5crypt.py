"""Vectors for the bundled md5crypt.

The expected values were produced with CPython 3.11's ``crypt.crypt(pw, '$1$' +
salt)`` and are pinned here so the test still means something on 3.13+, where
the ``crypt`` module is gone -- which is precisely why the addon carries its own
implementation.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'plugin.video.webshare.cz'))

from resources.lib.md5crypt import md5crypt  # noqa: E402

VECTORS = [
    ('password', 'abcdefgh', '$1$abcdefgh$G//4keteveJp0qb8z2DxG/'),
    ('', 'salt', '$1$salt$UsdFqFVB.FsuinRDK5eE..'),
    ('heslo123', 'Xy7Zq1Ab', '$1$Xy7Zq1Ab$zUrY9uK7sNKqi2ub0ajvQ.'),
    ('dlouhe-heslo-s-diakritikou-ěščřž', 's0meSalt',
     '$1$s0meSalt$fZdGanywIzICjrjwK3IPR/'),
    ('a' * 40, '12345678', '$1$12345678$beiWYJUUHF.ZVo9A4ag9w0'),
    ('p', 'a', '$1$a$LJ.B8l/tL59wA7Hl5/EO4/'),
]


class Md5CryptTest(unittest.TestCase):
    def test_known_vectors(self):
        for password, salt, expected in VECTORS:
            with self.subTest(password=password, salt=salt):
                self.assertEqual(md5crypt(password, salt), expected)

    def test_accepts_bytes(self):
        self.assertEqual(md5crypt(b'password', b'abcdefgh'),
                         '$1$abcdefgh$G//4keteveJp0qb8z2DxG/')

    def test_salt_longer_than_eight_is_truncated(self):
        self.assertEqual(md5crypt('x', '0123456789abc'),
                         md5crypt('x', '01234567'))

    def test_salt_may_carry_the_magic_prefix(self):
        self.assertEqual(md5crypt('password', '$1$abcdefgh$'),
                         md5crypt('password', 'abcdefgh'))

    def test_utf8_password_is_not_ascii_mangled(self):
        # A str and its UTF-8 bytes must hash identically.
        self.assertEqual(md5crypt('žluťoučký', 'saltsalt'),
                         md5crypt('žluťoučký'.encode('utf-8'), b'saltsalt'))


if __name__ == '__main__':
    unittest.main()
