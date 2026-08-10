"""Kodi glue: settings access, logging, and version-tolerant list items.

Kodi 19 (Matrix) through 22 (Piers) are all in the wild.  The two places where
they disagree are the info-tag API (``ListItem.setInfo`` was deprecated in 20
in favour of ``InfoTagVideo``) and ``xbmc.translatePath`` (moved to
``xbmcvfs`` in 19).  Both are papered over here so the rest of the addon can be
written once.
"""

import sys
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

ADDON = xbmcaddon.Addon()
ADDON_ID = ADDON.getAddonInfo('id')
ADDON_NAME = ADDON.getAddonInfo('name')
ADDON_ICON = ADDON.getAddonInfo('icon')
ADDON_FANART = ADDON.getAddonInfo('fanart')

LOG_LEVELS = {
    'debug': xbmc.LOGDEBUG,
    'info': xbmc.LOGINFO,
    'warning': xbmc.LOGWARNING,
    'error': xbmc.LOGERROR,
}


def log(message, level='info'):
    xbmc.log('[%s] %s' % (ADDON_ID, message), LOG_LEVELS.get(level, xbmc.LOGINFO))


def localise(string_id):
    return ADDON.getLocalizedString(string_id)


def profile_dir():
    return xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))


def setting(key, default=''):
    try:
        value = ADDON.getSetting(key)
    except Exception:  # noqa: BLE001 - setting missing on a partial upgrade
        return default
    return value if value != '' else default


def setting_int(key, default=0):
    try:
        return int(setting(key, str(default)))
    except (TypeError, ValueError):
        return default


def setting_bool(key, default=False):
    value = setting(key, 'true' if default else 'false')
    return str(value).lower() == 'true'


def set_setting(key, value):
    ADDON.setSetting(key, str(value))


def open_settings():
    ADDON.openSettings()


def notify(message, heading=None, icon=xbmcgui.NOTIFICATION_INFO, time_ms=5000):
    xbmcgui.Dialog().notification(heading or ADDON_NAME, message, icon, time_ms)


def error(message):
    notify(message, icon=xbmcgui.NOTIFICATION_ERROR, time_ms=7000)


def ok_dialog(message, heading=None):
    xbmcgui.Dialog().ok(heading or ADDON_NAME, message)


def yesno(message, heading=None):
    return xbmcgui.Dialog().yesno(heading or ADDON_NAME, message)


def keyboard(heading, default='', hidden=False):
    """Ask for a line of text; returns ``None`` when the user cancels."""
    dialog = xbmc.Keyboard(default, heading, hidden)
    dialog.doModal()
    if not dialog.isConfirmed():
        return None
    return dialog.getText()


def select(heading, options):
    index = xbmcgui.Dialog().select(heading, options)
    return None if index < 0 else index


def build_url(base_url, **kwargs):
    params = {k: v for k, v in kwargs.items() if v not in (None, '')}
    return '%s?%s' % (base_url, urllib.parse.urlencode(params))


def human_size(num_bytes):
    if not num_bytes:
        return ''
    size = float(num_bytes)
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if size < 1024.0 or unit == 'TB':
            return '%.0f %s' % (size, unit) if unit in ('B', 'KB') else '%.2f %s' % (size, unit)
        size /= 1024.0
    return ''


def set_video_info(list_item, title=None, plot=None, duration=None,
                   mediatype='video'):
    """Populate the info tag on whichever API this Kodi exposes."""
    try:
        tag = list_item.getVideoInfoTag()
    except AttributeError:
        tag = None
    if tag is not None and hasattr(tag, 'setTitle'):
        if title:
            tag.setTitle(title)
        if plot:
            tag.setPlot(plot)
        if duration:
            tag.setDuration(int(duration))
        tag.setMediaType(mediatype)
        return
    info = {'mediatype': mediatype}
    if title:
        info['title'] = title
    if plot:
        info['plot'] = plot
    if duration:
        info['duration'] = int(duration)
    list_item.setInfo('video', info)


def list_item(label, icon=None, thumb=None, playable=False, plot=None,
              duration=None, label2=None, title=None):
    """``label`` may carry Kodi colour markup; ``title`` is the clean form
    that goes into the info tag, where markup would show up verbatim."""
    item = xbmcgui.ListItem(label=label, label2=label2 or '')
    art = {
        'icon': icon or ADDON_ICON,
        'thumb': thumb or icon or ADDON_ICON,
        'fanart': ADDON_FANART,
    }
    if thumb:
        art['poster'] = thumb
    item.setArt(art)
    set_video_info(item, title=title or label, plot=plot, duration=duration)
    if playable:
        item.setProperty('IsPlayable', 'true')
    return item


def end_directory(handle, succeeded=True, cache=False, content='videos',
                  sort_methods=(xbmcplugin.SORT_METHOD_NONE,)):
    if content:
        xbmcplugin.setContent(handle, content)
    for method in sort_methods:
        xbmcplugin.addSortMethod(handle, method)
    xbmcplugin.endOfDirectory(handle, succeeded=succeeded, cacheToDisc=cache)


def refresh():
    xbmc.executebuiltin('Container.Refresh')


def parse_args(argv=None):
    argv = argv if argv is not None else sys.argv
    base_url = argv[0]
    handle = int(argv[1])
    query = urllib.parse.parse_qs(argv[2][1:]) if len(argv) > 2 else {}
    params = {key: values[0] for key, values in query.items()}
    return base_url, handle, params
