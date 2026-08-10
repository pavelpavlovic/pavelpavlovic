"""Navigation and rendering for the Webshare.cz plugin."""

import xbmcgui
import xbmcplugin

from . import kodiutils as ku
from .api import CATEGORIES, SORT_OPTIONS, NotLoggedIn, WebshareError
from .session import Session
from .store import JsonList

# String ids, mirrored in resources/language/*/strings.po.
S_SEARCH = 30100
S_SEARCH_HISTORY = 30101
S_WS_HISTORY = 30102
S_FAVOURITES = 30103
S_ACCOUNT = 30104
S_SETTINGS = 30105
S_NEXT_PAGE = 30106
S_CLEAR_HISTORY = 30107
S_REMOVE_ENTRY = 30108
S_FILE_INFO = 30109
S_ADD_FAVOURITE = 30110
S_REMOVE_FAVOURITE = 30111

S_ENTER_QUERY = 30200
S_NO_CREDENTIALS = 30201
S_LOGIN_FAILED = 30202
S_NO_RESULTS = 30203
S_LINK_FAILED = 30204
S_ACCOUNT_VIP = 30205
S_ACCOUNT_NO_VIP = 30206
S_UUID_RESET = 30207
S_HISTORY_EMPTY = 30208
S_ERROR = 30209
S_ENTER_FILE_PASSWORD = 30210
S_LOGGED_IN_AS = 30211
S_PAGE_OF = 30212
S_STORED_FILES = 30213

SORT_LABELS = {
    'recent': 30300,
    'rating': 30301,
    'largest': 30302,
    'smallest': 30303,
    'relevance': 30304,
}


class Router(object):
    def __init__(self, base_url, handle, params):
        self.base_url = base_url
        self.handle = handle
        self.params = params
        profile = ku.profile_dir()
        self.session = Session(profile, self._credentials, logger=ku.log)
        self.searches = JsonList(profile, 'searches.json', 'query', limit=50)
        self.favourites = JsonList(profile, 'favourites.json', 'ident', limit=500)

    # ----------------------------------------------------------- helpers

    @staticmethod
    def _credentials():
        return ku.setting('username'), ku.setting('password')

    def url(self, **kwargs):
        return ku.build_url(self.base_url, **kwargs)

    @property
    def page_size(self):
        return max(10, min(200, ku.setting_int('page_size', 50)))

    @property
    def category(self):
        value = ku.setting('category', 'video')
        return value if value in CATEGORIES else 'video'

    @property
    def sort(self):
        value = ku.setting('sort', 'recent')
        return value if value in SORT_OPTIONS else 'recent'

    @property
    def download_type(self):
        return 'file_download' if ku.setting_bool('force_download_link') else 'video_stream'

    def _add_dir(self, label, icon=None, **kwargs):
        xbmcplugin.addDirectoryItem(
            self.handle, self.url(**kwargs),
            ku.list_item(label, icon=icon), isFolder=True)

    # ------------------------------------------------------------- routes

    def dispatch(self):
        action = self.params.get('action', 'root')
        handler = getattr(self, 'action_' + action, None)
        if handler is None:
            ku.log('Unknown action %r, falling back to root' % action, 'warning')
            handler = self.action_root
        try:
            handler()
        except NotLoggedIn as exc:
            ku.log('Not logged in: %s' % exc, 'warning')
            self._fail(ku.localise(S_NO_CREDENTIALS))
            ku.open_settings()
        except WebshareError as exc:
            ku.log('API error: %s' % exc, 'error')
            self._fail(ku.localise(S_ERROR) % str(exc))

    def _fail(self, message):
        ku.error(message)
        if self.handle >= 0:
            if self.params.get('action') == 'play':
                xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
            else:
                ku.end_directory(self.handle, succeeded=False)

    def action_root(self):
        self._add_dir(ku.localise(S_SEARCH), action='search')
        self._add_dir(ku.localise(S_SEARCH_HISTORY), action='searches')
        self._add_dir(ku.localise(S_FAVOURITES), action='favourites')
        self._add_dir(ku.localise(S_WS_HISTORY), action='wshistory')
        self._add_dir(ku.localise(S_ACCOUNT), action='account')
        self._add_dir(ku.localise(S_SETTINGS), action='settings')
        ku.end_directory(self.handle, content='')

    def action_settings(self):
        ku.open_settings()
        ku.end_directory(self.handle, succeeded=False, content='')

    def action_search(self):
        query = ku.keyboard(ku.localise(S_ENTER_QUERY),
                            self.params.get('query', ''))
        if not query:
            ku.end_directory(self.handle, succeeded=False, content='')
            return
        self.searches.add({'query': query})
        self._render_results(query, 0)

    def action_results(self):
        query = self.params.get('query', '')
        offset = int(self.params.get('offset', 0) or 0)
        if not query:
            self.action_root()
            return
        self._render_results(query, offset)

    def action_searches(self):
        entries = self.searches.all()
        if not entries:
            ku.notify(ku.localise(S_HISTORY_EMPTY))
            ku.end_directory(self.handle, succeeded=True, content='')
            return
        for entry in entries:
            query = entry['query']
            item = ku.list_item(query)
            item.addContextMenuItems([
                (ku.localise(S_REMOVE_ENTRY),
                 'RunPlugin(%s)' % self.url(action='forget_search', query=query)),
                (ku.localise(S_CLEAR_HISTORY),
                 'RunPlugin(%s)' % self.url(action='clear_searches')),
            ])
            xbmcplugin.addDirectoryItem(
                self.handle, self.url(action='results', query=query),
                item, isFolder=True)
        ku.end_directory(self.handle, content='')

    def action_forget_search(self):
        self.searches.remove(self.params.get('query', ''))
        ku.refresh()

    def action_clear_searches(self):
        if ku.yesno(ku.localise(S_CLEAR_HISTORY)):
            self.searches.clear()
            ku.refresh()

    def action_favourites(self):
        entries = self.favourites.all()
        if not entries:
            ku.notify(ku.localise(S_HISTORY_EMPTY))
            ku.end_directory(self.handle, succeeded=True)
            return
        for entry in entries:
            self._add_file(entry, favourite=True)
        ku.end_directory(self.handle)

    def action_wshistory(self):
        offset = int(self.params.get('offset', 0) or 0)
        result = self.session.call('history', offset=offset, limit=self.page_size)
        files = result['files']
        if not files:
            ku.notify(ku.localise(S_HISTORY_EMPTY))
            ku.end_directory(self.handle, succeeded=True)
            return
        for entry in files:
            self._add_file(entry)
        if len(files) >= self.page_size:
            self._add_dir(ku.localise(S_NEXT_PAGE), action='wshistory',
                          offset=offset + self.page_size)
        ku.end_directory(self.handle)

    def action_favourite(self):
        ident = self.params.get('ident', '')
        if not ident:
            return
        self.favourites.add({
            'ident': ident,
            'name': self.params.get('name', ident),
            'size': int(self.params.get('size', 0) or 0),
            'img': self.params.get('img', ''),
        })
        ku.notify(self.params.get('name', ident))

    def action_unfavourite(self):
        self.favourites.remove(self.params.get('ident', ''))
        ku.refresh()

    def action_account(self):
        data = self.session.account()
        name = data.get('username') or data.get('email') or '?'
        lines = [ku.localise(S_LOGGED_IN_AS) % name]
        if data.get('vip'):
            lines.append(ku.localise(S_ACCOUNT_VIP) % (data.get('vip_until') or '?'))
        else:
            lines.append(ku.localise(S_ACCOUNT_NO_VIP))
        if data.get('files'):
            lines.append(ku.localise(S_STORED_FILES) % (
                data['files'], ku.human_size(data.get('bytes', 0))))
        ku.ok_dialog('\n'.join(lines))
        ku.end_directory(self.handle, succeeded=False, content='')

    def action_fileinfo(self):
        ident = self.params.get('ident', '')
        if not ident:
            return
        info = self.session.call('file_info', ident)
        lines = [info.get('name', ident), ku.human_size(info.get('size', 0))]
        if info.get('width') and info.get('height'):
            lines.append('%sx%s' % (info['width'], info['height']))
        for key in ('format', 'fps'):
            if info.get(key):
                lines.append('%s: %s' % (key, info[key]))
        if info.get('length'):
            minutes, seconds = divmod(int(info['length']), 60)
            lines.append('%d:%02d' % (minutes, seconds))
        ku.ok_dialog('\n'.join(line for line in lines if line))

    def action_reset_uuid(self):
        self.session.reset_device_uuid()
        ku.notify(ku.localise(S_UUID_RESET))

    def action_check_login(self):
        ok, message = self.session.check()
        if ok:
            ku.ok_dialog(ku.localise(S_LOGGED_IN_AS) % message)
        else:
            ku.ok_dialog(ku.localise(S_LOGIN_FAILED) % message)

    def action_play(self):
        ident = self.params.get('ident', '')
        name = self.params.get('name', '')
        if not ident:
            self._fail(ku.localise(S_LINK_FAILED) % 'missing ident')
            return

        password = None
        if self.params.get('protected') == '1':
            entered = ku.keyboard(ku.localise(S_ENTER_FILE_PASSWORD), hidden=True)
            if entered is None:
                xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
                return
            password = self.session.api.hash_file_password(ident, entered)

        link = self.session.call(
            'file_link', ident,
            download_type=self.download_type,
            device_uuid=self.session.device_uuid,
            password=password,
        )
        item = xbmcgui.ListItem(label=name, path=link)
        ku.set_video_info(item, title=name)
        # Webshare serves plain progressive MP4/MKV over HTTPS, so no inputstream
        # handler is needed; seeking works through ordinary range requests.
        xbmcplugin.setResolvedUrl(self.handle, True, item)

    # ---------------------------------------------------------- rendering

    def _render_results(self, query, offset):
        result = self.session.call(
            'search', query,
            offset=offset, limit=self.page_size,
            category=self.category, sort=self.sort)
        files = result['files']
        total = result['total']

        if not files:
            ku.notify(ku.localise(S_NO_RESULTS))
            ku.end_directory(self.handle, succeeded=True)
            return

        for entry in files:
            self._add_file(entry)

        if offset + len(files) < total:
            page = offset // self.page_size + 2
            pages = (total + self.page_size - 1) // self.page_size
            label = '%s (%s)' % (ku.localise(S_NEXT_PAGE),
                                 ku.localise(S_PAGE_OF) % (page, pages))
            self._add_dir(label, action='results', query=query,
                          offset=offset + self.page_size)
        ku.end_directory(self.handle)

    def _add_file(self, entry, favourite=False):
        ident = entry.get('ident')
        if not ident:
            return
        name = entry.get('name') or ident
        size = ku.human_size(entry.get('size', 0))
        label = '%s [COLOR gray][%s][/COLOR]' % (name, size) if size else name

        plot_lines = [name]
        if size:
            plot_lines.append(size)
        votes = entry.get('positive_votes', 0), entry.get('negative_votes', 0)
        if any(votes):
            plot_lines.append('+%s / -%s' % votes)

        item = ku.list_item(label, title=name, thumb=entry.get('img') or None,
                            playable=True, plot='\n'.join(plot_lines))

        protected = '1' if entry.get('password') or entry.get('protected') else ''
        play_url = self.url(action='play', ident=ident, name=name,
                            protected=protected)

        context = [(ku.localise(S_FILE_INFO),
                    'RunPlugin(%s)' % self.url(action='fileinfo', ident=ident))]
        if favourite:
            context.append((ku.localise(S_REMOVE_FAVOURITE),
                            'RunPlugin(%s)' % self.url(action='unfavourite',
                                                       ident=ident)))
        else:
            context.append((ku.localise(S_ADD_FAVOURITE),
                            'RunPlugin(%s)' % self.url(
                                action='favourite', ident=ident, name=name,
                                size=str(entry.get('size', 0)),
                                img=entry.get('img', ''))))
        item.addContextMenuItems(context)

        xbmcplugin.addDirectoryItem(self.handle, play_url, item, isFolder=False)


def run(argv=None):
    base_url, handle, params = ku.parse_args(argv)
    Router(base_url, handle, params).dispatch()
