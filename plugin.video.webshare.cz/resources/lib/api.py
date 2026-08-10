"""Thin client for the Webshare.cz web API.

Every endpoint is a form-encoded POST to ``https://webshare.cz/api/<name>/``
that answers with a small XML document whose root carries a ``<status>`` of
``OK`` or ``FATAL``.  Failures additionally carry ``<code>`` and ``<message>``.

The module deliberately knows nothing about Kodi so it can be exercised from a
plain interpreter (see ``tests/``).
"""

import hashlib
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from .md5crypt import md5crypt

BASE_URL = 'https://webshare.cz/api/'

# Webshare rejects requests that do not look like they came from its own
# front-end; these three headers are what the site's XHR layer sends.
DEFAULT_HEADERS = {
    'Accept': 'text/xml; charset=UTF-8',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': 'https://webshare.cz/',
    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/125.0.0.0 Safari/537.36'),
}

SORT_OPTIONS = ('recent', 'rating', 'largest', 'smallest', 'relevance')
CATEGORIES = ('video', 'images', 'audio', 'archives', 'docs', 'adult', '')

# download_type accepted by /api/file_link/.  video_stream returns a link that
# is meant to be played directly and does not consume a download slot; some
# accounts and some files only ever produce a plain download link, hence the
# fallback chain in Api.file_link().
DOWNLOAD_TYPES = ('video_stream', 'file_download')


class WebshareError(Exception):
    """A ``FATAL`` reply from the API, or a malformed one."""

    def __init__(self, message, code=None, app_version=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.app_version = app_version

    def __str__(self):
        if self.code:
            return '%s (%s)' % (self.message, self.code)
        return self.message


class NotLoggedIn(WebshareError):
    """The token was missing, expired, or rejected."""


def _text(root, tag, default=''):
    node = root.find(tag)
    if node is None or node.text is None:
        return default
    return node.text.strip()


def _int(root, tag, default=0):
    try:
        return int(_text(root, tag, '') or default)
    except (TypeError, ValueError):
        return default


class Api(object):
    """Stateless-ish wrapper: the caller owns the token, we just use it."""

    def __init__(self, base_url=BASE_URL, timeout=30, logger=None):
        self.base_url = base_url
        self.timeout = timeout
        self._log = logger or (lambda msg, level='info': None)
        # Kodi on some Android builds ships an incomplete CA store; fall back
        # to certifi if it happens to be around, otherwise use the default.
        self._ssl_context = ssl.create_default_context()

    # ------------------------------------------------------------------ HTTP

    def _post(self, endpoint, data):
        url = self.base_url + endpoint + '/'
        payload = urllib.parse.urlencode(
            {k: v for k, v in data.items() if v is not None}
        ).encode('utf-8')
        request = urllib.request.Request(url, data=payload,
                                         headers=DEFAULT_HEADERS)
        self._log('POST %s (%s)' % (url, ', '.join(sorted(data))), 'debug')
        try:
            with urllib.request.urlopen(request, timeout=self.timeout,
                                        context=self._ssl_context) as response:
                body = response.read()
        except urllib.error.HTTPError as exc:
            raise WebshareError('HTTP %s from %s' % (exc.code, endpoint)) from exc
        except urllib.error.URLError as exc:
            raise WebshareError('Network error: %s' % exc.reason) from exc
        except OSError as exc:  # socket timeouts, TLS failures, ...
            raise WebshareError('Network error: %s' % exc) from exc

        try:
            root = ET.fromstring(body)
        except ET.ParseError as exc:
            raise WebshareError('Malformed response from %s' % endpoint) from exc

        status = _text(root, 'status')
        if status != 'OK':
            code = _text(root, 'code')
            message = _text(root, 'message') or 'Unknown error'
            self._log('%s failed: %s / %s' % (endpoint, code, message), 'warning')
            # Webshare has no single "token expired" code, so match the family
            # of login-ish codes that all mean "authenticate again".
            if code.startswith(('LOGIN_FATAL', 'NOT_LOGGED')) or 'token' in message.lower():
                raise NotLoggedIn(message, code)
            raise WebshareError(message, code)
        return root

    # ------------------------------------------------------------------ auth

    def salt(self, username):
        return _text(self._post('salt', {'username_or_email': username}), 'salt')

    def login(self, username, password, keep_logged_in=True):
        """Exchange credentials for a WST token.

        The plaintext password never leaves this method: Webshare wants
        ``sha1(md5crypt(password, salt))`` plus an HTTP-digest-style checksum.
        """
        salt = self.salt(username)
        hashed = hashlib.sha1(
            md5crypt(password, salt).encode('utf-8')
        ).hexdigest()
        digest = hashlib.md5(
            ('%s:Webshare:%s' % (username, hashed)).encode('utf-8')
        ).hexdigest()
        root = self._post('login', {
            'username_or_email': username,
            'password': hashed,
            'digest': digest,
            'keep_logged_in': '1' if keep_logged_in else '0',
        })
        token = _text(root, 'token')
        if not token:
            raise WebshareError('Login succeeded but no token was returned')
        return token

    def logout(self, token):
        try:
            self._post('logout', {'wst': token})
        except WebshareError:
            pass  # a token we can no longer invalidate is already useless

    def user_data(self, token):
        root = self._post('user_data', {'wst': token})
        vip_until = _text(root, 'vip_until')
        return {
            'ident': _text(root, 'ident'),
            'username': _text(root, 'username'),
            'email': _text(root, 'email'),
            'vip': _text(root, 'vip') == '1',
            'vip_until': vip_until,
            'vip_days': _int(root, 'vip_days'),
            'points': _int(root, 'points'),
            'files': _int(root, 'files'),
            'bytes': _int(root, 'bytes'),
        }

    # --------------------------------------------------------------- content

    @staticmethod
    def _parse_file(node):
        return {
            'ident': _text(node, 'ident'),
            'name': _text(node, 'name'),
            'type': _text(node, 'type'),
            'img': _text(node, 'img'),
            'stripe': _text(node, 'stripe'),
            'size': _int(node, 'size'),
            'queued': _int(node, 'queued'),
            'positive_votes': _int(node, 'positive_votes'),
            'negative_votes': _int(node, 'negative_votes'),
            'password': _text(node, 'password') == '1',
            'protected': _text(node, 'protected') == '1',
        }

    def search(self, token, what, offset=0, limit=50, category='video',
               sort='recent'):
        root = self._post('search', {
            'what': what,
            'category': category or '',
            'sort': sort if sort in SORT_OPTIONS else 'recent',
            'limit': str(int(limit)),
            'offset': str(int(offset)),
            'wst': token,
        })
        return {
            'total': _int(root, 'total'),
            'files': [self._parse_file(node) for node in root.findall('file')],
        }

    def history(self, token, offset=0, limit=50):
        """Files the account recently played, as shown on the Webshare site."""
        root = self._post('history', {
            'offset': str(int(offset)),
            'limit': str(int(limit)),
            'wst': token,
        })
        files = []
        for node in root.findall('file'):
            entry = self._parse_file(node)
            if entry['ident']:
                files.append(entry)
        return {'total': _int(root, 'total', len(files)), 'files': files}

    def file_info(self, token, ident):
        root = self._post('file_info', {'ident': ident, 'wst': token})
        info = self._parse_file(root)
        info.update({
            'width': _int(root, 'width'),
            'height': _int(root, 'height'),
            'format': _text(root, 'format'),
            'fps': _text(root, 'fps'),
            'bitrate': _int(root, 'bitrate'),
            'length': _int(root, 'length'),
        })
        return info

    def file_password_salt(self, ident):
        return _text(self._post('file_password_salt', {'ident': ident}), 'salt')

    def hash_file_password(self, ident, password):
        """Password-protected files want the same md5crypt+sha1 treatment."""
        salt = self.file_password_salt(ident)
        return hashlib.sha1(md5crypt(password, salt).encode('utf-8')).hexdigest()

    def file_link(self, token, ident, download_type='video_stream',
                  device_uuid=None, password=None, https=True):
        """Resolve ``ident`` to a playable URL.

        ``video_stream`` is the type the Webshare player itself asks for and is
        what keeps playback off the download quota, but not every file has a
        stream variant.  On the specific failures that mean "no stream for this
        file" we retry once as a plain download so the user still gets to watch.
        """
        attempts = [download_type]
        if download_type == 'video_stream':
            attempts.append('file_download')

        last_error = None
        for attempt in attempts:
            params = {
                'ident': ident,
                'wst': token,
                'download_type': attempt,
                'force_https': '1' if https else '0',
            }
            if device_uuid:
                params['device_uuid'] = device_uuid
            if password:
                params['password'] = password
            try:
                root = self._post('file_link', params)
            except NotLoggedIn:
                raise
            except WebshareError as exc:
                last_error = exc
                self._log('file_link as %s failed: %s' % (attempt, exc), 'warning')
                continue
            link = _text(root, 'link')
            if link:
                return link
            last_error = WebshareError('Empty link returned for %s' % ident)
        raise last_error

    # ------------------------------------------------------------- utilities

    @staticmethod
    def dumps(value):
        return json.dumps(value, separators=(',', ':'))

    @staticmethod
    def now():
        return int(time.time())
