"""Token lifecycle: cache a WST on disk and re-login transparently.

Webshare tokens issued with ``keep_logged_in=1`` are long-lived but not
eternal, and they are also invalidated whenever the user changes their password
elsewhere.  Rather than asking the user to re-enter anything, every call goes
through :meth:`Session.call`, which retries exactly once after a fresh login
when the API says the token is no good.
"""

import json
import os
import uuid

from .api import Api, NotLoggedIn, WebshareError

TOKEN_FILE = 'session.json'
# Re-login proactively rather than letting a stale token surface as an error
# in the middle of playback.
MAX_TOKEN_AGE = 60 * 60 * 24 * 14


class Session(object):
    def __init__(self, profile_dir, credentials, logger=None, api=None):
        """``credentials`` is a callable returning ``(username, password)``.

        It is a callable and not a pair so that a password changed in the Kodi
        settings dialog is picked up without recreating the session.
        """
        self.profile_dir = profile_dir
        self._credentials = credentials
        self._log = logger or (lambda msg, level='info': None)
        self.api = api or Api(logger=self._log)
        self._state = self._load()

    # ------------------------------------------------------------- on disk

    @property
    def _path(self):
        return os.path.join(self.profile_dir, TOKEN_FILE)

    def _load(self):
        try:
            with open(self._path, 'r', encoding='utf-8') as handle:
                state = json.load(handle)
        except (OSError, ValueError):
            return {}
        return state if isinstance(state, dict) else {}

    def _save(self):
        try:
            os.makedirs(self.profile_dir, exist_ok=True)
            with open(self._path, 'w', encoding='utf-8') as handle:
                json.dump(self._state, handle)
        except OSError as exc:
            self._log('Could not persist session: %s' % exc, 'warning')

    def _forget(self):
        self._state.pop('token', None)
        self._state.pop('token_time', None)
        self._state.pop('token_user', None)
        self._save()

    # ------------------------------------------------------------- identity

    @property
    def device_uuid(self):
        """Stable per-installation id, sent with every ``file_link`` call.

        Webshare ties stream links to the requesting device; reusing one value
        keeps a single Kodi box from looking like an endless stream of new
        devices, which is what trips its abuse limits.
        """
        value = self._state.get('device_uuid')
        if not value:
            value = str(uuid.uuid4())
            self._state['device_uuid'] = value
            self._save()
        return value

    def reset_device_uuid(self):
        self._state.pop('device_uuid', None)
        self._save()
        return self.device_uuid

    # --------------------------------------------------------------- tokens

    def token(self, force_refresh=False):
        username, password = self._credentials()
        if not username or not password:
            raise NotLoggedIn('No credentials configured')

        cached = self._state.get('token')
        fresh = (self.api.now() - self._state.get('token_time', 0)) < MAX_TOKEN_AGE
        same_user = self._state.get('token_user') == username
        if cached and fresh and same_user and not force_refresh:
            return cached

        self._log('Requesting a new Webshare token', 'info')
        token = self.api.login(username, password)
        self._state.update({
            'token': token,
            'token_time': self.api.now(),
            'token_user': username,
        })
        self._save()
        return token

    def call(self, method, *args, **kwargs):
        """Run ``self.api.<method>(token, *args)`` with one re-login retry."""
        function = getattr(self.api, method)
        try:
            return function(self.token(), *args, **kwargs)
        except NotLoggedIn:
            self._log('Token rejected, logging in again', 'info')
            self._forget()
            return function(self.token(force_refresh=True), *args, **kwargs)

    def logout(self):
        token = self._state.get('token')
        if token:
            self.api.logout(token)
        self._forget()

    def account(self):
        return self.call('user_data')

    def check(self):
        """Validate the stored credentials; returns ``(ok, message)``."""
        try:
            data = self.account()
        except WebshareError as exc:
            return False, str(exc)
        return True, data.get('username') or data.get('email') or ''
