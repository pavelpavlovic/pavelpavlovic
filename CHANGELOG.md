# Changelog

## 1.0.0

First release.

- Search Webshare.cz with paging, a configurable page size, category and sort
  order.
- Local search history and favourites, plus the watch history stored on the
  Webshare account itself.
- Playback through `file_link`, requested as `video_stream` with a stable
  per-installation device id, falling back to a plain download link when a file
  has no stream variant.
- Password-protected files are supported; the password is hashed with the
  file's own salt before it is sent.
- The login token is cached in the addon profile and refreshed automatically,
  so changing the Webshare password only requires updating the settings.
- Bundled pure-python `md5crypt`, verified byte-for-byte against
  `crypt.crypt(pw, '$1$' + salt)`. Login therefore works on Python 3.13 and
  later, where the standard library `crypt` module no longer exists — the usual
  reason older Webshare addons stopped being able to log in.
