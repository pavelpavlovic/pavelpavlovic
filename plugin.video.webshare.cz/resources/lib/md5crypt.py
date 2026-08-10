"""Pure-python implementation of the FreeBSD MD5-crypt hash (``$1$``).

Webshare derives the password digest that is sent to ``/api/login/`` from
``sha1(md5crypt(password, salt))``.  CPython used to expose this through the
``crypt`` module, but ``crypt`` was deprecated in 3.11 and removed outright in
3.13, and it never existed on Windows or Android at all.  Kodi ships a bare
CPython without ``passlib``, so the algorithm is implemented here instead of
depending on anything that may or may not be present on the user's box.

The output is byte-for-byte identical to ``crypt.crypt(pw, '$1$' + salt)``.
"""

from hashlib import md5

__all__ = ['md5crypt']

ITOA64 = './0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
MAGIC = b'$1$'


def _to64(value, length):
    """Encode ``value`` as ``length`` characters of the crypt(3) alphabet."""
    out = []
    for _ in range(length):
        out.append(ITOA64[value & 0x3F])
        value >>= 6
    return ''.join(out)


def md5crypt(password, salt, magic=MAGIC):
    """Return the full ``$1$<salt>$<hash>`` string for ``password``.

    ``password`` and ``salt`` may be ``str`` or ``bytes``; str is encoded as
    UTF-8, which is what Webshare's own web client does.  A salt longer than
    eight characters is truncated, and everything from a ``$`` onwards is
    dropped, both per the reference implementation.
    """
    if isinstance(password, str):
        password = password.encode('utf-8')
    if isinstance(salt, str):
        salt = salt.encode('utf-8')

    if salt.startswith(magic):
        salt = salt[len(magic):]
    salt = salt.split(b'$', 1)[0][:8]

    ctx = md5(password + magic + salt)

    # As many bytes of md5(pw + salt + pw) as the password is long.
    alt = md5(password + salt + password).digest()
    for i in range(len(password), 0, -16):
        ctx.update(alt[:min(16, i)])

    # Then a nul/first-password-byte dance driven by the password length.
    # The reference code wipes its scratch buffer first, so the "1 byte of the
    # digest" branch is really a nul byte.
    i = len(password)
    while i:
        ctx.update(b'\0' if i & 1 else password[:1])
        i >>= 1

    digest = ctx.digest()

    # 1000 rounds of deliberate key strengthening.
    for i in range(1000):
        ctx = md5()
        ctx.update(password if i & 1 else digest)
        if i % 3:
            ctx.update(salt)
        if i % 7:
            ctx.update(password)
        ctx.update(digest if i & 1 else password)
        digest = ctx.digest()

    # Non-obvious byte order, straight from the reference implementation.
    encoded = ''
    for a, b, c in ((0, 6, 12), (1, 7, 13), (2, 8, 14), (3, 9, 15), (4, 10, 5)):
        encoded += _to64((digest[a] << 16) | (digest[b] << 8) | digest[c], 4)
    encoded += _to64(digest[11], 2)

    return (magic + salt + b'$').decode('ascii') + encoded
