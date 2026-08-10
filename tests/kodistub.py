"""Minimal stand-ins for the xbmc* modules so the UI layer can be tested.

Kodi's Python modules only exist inside Kodi.  These stubs implement just
enough of the surface the addon touches, and record what was rendered so the
tests can assert on it.
"""

import sys
import types

LOGDEBUG, LOGINFO, LOGWARNING, LOGERROR = 0, 1, 2, 3
NOTIFICATION_INFO, NOTIFICATION_ERROR, NOTIFICATION_WARNING = 'info', 'error', 'warning'

SORT_METHOD_NONE = 0
SORT_METHOD_LABEL = 1
SORT_METHOD_SIZE = 2


class Recorder(object):
    """Everything the fake Kodi saw during one dispatch."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.directory_items = []   # (url, label, is_folder)
        self.resolved = []          # (succeeded, path)
        self.notifications = []
        self.dialogs = []
        self.settings_opened = 0
        self.keyboard_answers = []
        self.yesno_answer = True
        self.ended = []
        self.logs = []
        self.builtins = []


RECORDER = Recorder()


class ListItem(object):
    def __init__(self, label='', label2='', path=''):
        self.label = label
        self.label2 = label2
        self.path = path
        self.art = {}
        self.info = {}
        self.properties = {}
        self.context = []

    def setArt(self, art):
        self.art.update(art)

    def setInfo(self, _type, info):
        self.info.update(info)

    def setProperty(self, key, value):
        self.properties[key] = value

    def getVideoInfoTag(self):
        raise AttributeError('InfoTagVideo not available in this stub')

    def addContextMenuItems(self, items, replaceItems=False):
        self.context.extend(items)

    def setPath(self, path):
        self.path = path


class Dialog(object):
    def notification(self, heading, message, icon=None, time=5000, sound=True):
        RECORDER.notifications.append((heading, message, icon))

    def ok(self, heading, message):
        RECORDER.dialogs.append((heading, message))
        return True

    def yesno(self, heading, message, *args, **kwargs):
        RECORDER.dialogs.append((heading, message))
        return RECORDER.yesno_answer

    def select(self, heading, options, *args, **kwargs):
        return 0 if options else -1


class Keyboard(object):
    def __init__(self, default='', heading='', hidden=False):
        self.default = default
        self.heading = heading
        self.hidden = hidden
        self._text = None

    def doModal(self):
        self._text = (RECORDER.keyboard_answers.pop(0)
                      if RECORDER.keyboard_answers else None)

    def isConfirmed(self):
        return self._text is not None

    def getText(self):
        return self._text or ''


class Addon(object):
    SETTINGS = {}
    INFO = {
        'id': 'plugin.video.webshare.cz',
        'name': 'Webshare.cz',
        'icon': 'icon.png',
        'fanart': 'fanart.png',
        'profile': 'special://profile/addon_data/plugin.video.webshare.cz/',
    }

    def __init__(self, *args):
        pass

    def getAddonInfo(self, key):
        return self.INFO.get(key, '')

    def getSetting(self, key):
        return self.SETTINGS.get(key, '')

    def setSetting(self, key, value):
        self.SETTINGS[key] = value

    def openSettings(self):
        RECORDER.settings_opened += 1

    def getLocalizedString(self, string_id):
        # Round-trips the id so tests can assert on it, while keeping the
        # %s/%d placeholders the real strings.po carries.
        return {
            30202: 'login failed: %s',
            30204: 'link failed: %s',
            30205: 'vip until %s',
            30209: 'error: %s',
            30211: 'logged in as %s',
            30212: 'page %d of %d',
            30213: 'files: %s (%s)',
        }.get(string_id, 'S%d' % string_id)


def install(profile_dir):
    """Register the stub modules in ``sys.modules``."""
    Addon.INFO['profile'] = profile_dir

    xbmc = types.ModuleType('xbmc')
    xbmc.LOGDEBUG, xbmc.LOGINFO = LOGDEBUG, LOGINFO
    xbmc.LOGWARNING, xbmc.LOGERROR = LOGWARNING, LOGERROR
    xbmc.log = lambda message, level=LOGINFO: RECORDER.logs.append((level, message))
    xbmc.Keyboard = Keyboard
    xbmc.executebuiltin = lambda command: RECORDER.builtins.append(command)

    xbmcaddon = types.ModuleType('xbmcaddon')
    xbmcaddon.Addon = Addon

    xbmcgui = types.ModuleType('xbmcgui')
    xbmcgui.ListItem = ListItem
    xbmcgui.Dialog = Dialog
    xbmcgui.NOTIFICATION_INFO = NOTIFICATION_INFO
    xbmcgui.NOTIFICATION_ERROR = NOTIFICATION_ERROR
    xbmcgui.NOTIFICATION_WARNING = NOTIFICATION_WARNING

    xbmcplugin = types.ModuleType('xbmcplugin')
    xbmcplugin.SORT_METHOD_NONE = SORT_METHOD_NONE
    xbmcplugin.SORT_METHOD_LABEL = SORT_METHOD_LABEL
    xbmcplugin.SORT_METHOD_SIZE = SORT_METHOD_SIZE
    xbmcplugin.addDirectoryItem = (
        lambda handle, url, listitem, isFolder=False, totalItems=0:
        RECORDER.directory_items.append((url, listitem, isFolder)))
    xbmcplugin.endOfDirectory = (
        lambda handle, succeeded=True, updateListing=False, cacheToDisc=True:
        RECORDER.ended.append(succeeded))
    xbmcplugin.setResolvedUrl = (
        lambda handle, succeeded, listitem:
        RECORDER.resolved.append((succeeded, getattr(listitem, 'path', ''))))
    xbmcplugin.setContent = lambda handle, content: None
    xbmcplugin.addSortMethod = lambda handle, method: None

    xbmcvfs = types.ModuleType('xbmcvfs')
    xbmcvfs.translatePath = lambda path: path

    for module in (xbmc, xbmcaddon, xbmcgui, xbmcplugin, xbmcvfs):
        sys.modules[module.__name__] = module

    return RECORDER
