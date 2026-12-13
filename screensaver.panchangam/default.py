# -*- coding: utf-8 -*-
"""Panchangam Clock screensaver for Kodi (19 Matrix and later)."""
import os
import sys
import datetime
import json
import threading
import time
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()
PATH = ADDON.getAddonInfo('path')
sys.path.insert(0, os.path.join(PATH, 'resources', 'lib'))
import panchang as P  # noqa: E402

MEDIA = os.path.join(PATH, 'resources', 'media')
WHITE = os.path.join(MEDIA, 'white.png')
SCRIPTS = {'English': 'en', 'English (IAST)': 'iast', 'Telugu': 'te', 'Tamil': 'ta', 'Kannada': 'kn',
           'Malayalam': 'ml', 'Devanagari': 'sa'}
KUM, GOLD, IND = 'FFFF5A6E', 'FFF3C440', 'FF8F86E8'
# background top-left colour, bottom-right colour, accent
THEMES = {
    'Indigo night': ('120E26', '2E2470', 'EE8414'),
    'Temple saffron': ('3A1405', '8A3A0A', 'FFC94A'),
    'Peacock': ('04202A', '0B5563', 'F2C14E'),
    'Lotus maroon': ('2A0A18', '6B1D3E', 'FF9F7A'),
    'Forest': ('0B1F14', '1F4D33', 'E9C46A'),
    'Midnight black': ('000000', '1C1C1C', 'EE8414'),
}
# set by apply_theme()
BG1 = BG2 = SAF = 'FFEE8414'
INK, SOFT, LILAC, TRACK, BAND = 'FFF4EEE3', 'B3F4EEE3', 'CCF4EEE3', '33FFFFFF', '1AFFFFFF'


def hexcol(v, default):
    v = (v or '').strip().lstrip('#').upper()
    if len(v) == 6 and all(c in '0123456789ABCDEF' for c in v):
        return v
    return default


def apply_theme(cfg):
    global BG1, BG2, SAF
    c1, c2, acc = THEMES.get(cfg.theme, THEMES['Indigo night'])
    if cfg.theme == 'Custom':
        c1 = hexcol(cfg.c1, '120E26')
        c2 = hexcol(cfg.c2, '2E2470')
        acc = hexcol(cfg.accent, 'EE8414')
    if not cfg.gradient:
        c2 = c1
    BG1, BG2, SAF = 'FF' + c1, 'FF' + c2, 'FF' + acc
# each part of the day gets its own colour in a row, used for its name and its stretch of the bar (yellow is kept for 'now')
PART_COLORS = ('FF7CC4FF', 'FFFF9EC4', 'FF8EE0A0', 'FFC9A8FF')
WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
FULLWD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


def setting(k, default=''):
    try:
        v = ADDON.getSetting(k)
        return v if v != '' else default
    except Exception:
        return default


def ip_location(max_age=86400):
    """Approximate (name, lat, lon) from this device's public IP, cached for a day. None if unavailable."""
    d = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))
    cache = os.path.join(d, 'iploc.json')
    old = None
    try:
        old = json.load(open(cache))
        if time.time() - old['t'] < max_age:
            return old['name'], old['lat'], old['lon']
    except Exception:
        pass
    try:
        j = json.load(urllib.request.urlopen('https://ipwho.is/?fields=success,city,region,latitude,longitude', timeout=6))
        if not j.get('success', True):
            raise ValueError('lookup failed')
        name = ', '.join(x for x in (j.get('city'), j.get('region')) if x) or 'My location'
        rec = {'t': time.time(), 'name': name, 'lat': float(j['latitude']), 'lon': float(j['longitude'])}
        if not xbmcvfs.exists(d):
            xbmcvfs.mkdirs(d)
        json.dump(rec, open(cache, 'w'))
        return rec['name'], rec['lat'], rec['lon']
    except Exception as e:
        xbmc.log('Panchangam: IP location failed: %r' % (e,), xbmc.LOGWARNING)
        return (old['name'], old['lat'], old['lon']) if old else None


class Config(object):
    def __init__(self):
        cities = json.load(open(os.path.join(PATH, 'resources', 'lib', 'cities.json')))
        name = setting('city', 'New York, NY')
        c = next((c for c in cities if c[0] == name), cities[0])
        self.name, self.lat, self.lon = c
        if setting('auto_loc', 'true') == 'true':
            loc = ip_location()
            if loc:
                self.name, self.lat, self.lon = loc
        if setting('use_custom', 'false') == 'true':
            try:
                self.lat, self.lon = float(setting('lat')), float(setting('lon'))
                self.name = setting('place_name', 'My home')
            except ValueError:
                pass
        self.script = SCRIPTS.get(setting('script', 'English'), 'en')
        t = setting('tradition', 'Amanta')
        self.trad = 'tamil' if t.startswith('Tamil') else ('purnimanta' if t.startswith('Purnimanta') else 'amanta')
        self.h12 = setting('clock', '12-hour') == '12-hour'
        self.show_sank = setting('show_sank', 'true') == 'true'
        self.place = 'india' if setting('place', 'Americas').startswith('India') else 'americas'
        self.sank_rise = setting('sank_when', 'At this moment') == 'At sunrise'
        self.theme = setting('theme', 'Indigo night')
        self.gradient = setting('gradient', 'true') == 'true'
        self.c1, self.c2, self.accent = setting('c1', '#120E26'), setting('c2', '#2E2470'), setting('accent', '#EE8414')
        self.main_secs = int(setting('main_secs', '45').split()[0])
        self.sank_secs = int(setting('sank_secs', '60').split()[0])
        self.fade = setting('fade', 'true') == 'true'
        self.now_marker = {'Yellow line': 0, 'Small dot': 1, 'Arrow': 2, 'Kalachakra (rolling wheel)': 3}.get(setting('now_marker', 'Yellow line'), 0)
        self.rashi_mode = {'Off': 0, 'Moon rashi': 1, 'Moon and Sun rashi': 2}.get(setting('show_rashi', 'Moon rashi'), 1)


def local(ts):
    return time.localtime(ts)


def fmt_time(ts, h12, ref=None):
    lt = local(ts)
    if h12:
        h = lt.tm_hour % 12 or 12
        s = '%d:%02d %s' % (h, lt.tm_min, 'AM' if lt.tm_hour < 12 else 'PM')
    else:
        s = '%02d:%02d' % (lt.tm_hour, lt.tm_min)
    r = local(ref if ref else time.time())
    if (lt.tm_year, lt.tm_yday) != (r.tm_year, r.tm_yday):
        s = WD[(lt.tm_wday + 1) % 7] + ' ' + s
    return s


class Text(object):
    """Draws a Devanagari-source string either as a label (Latin scripts) or as a pre-rendered image."""

    def __init__(self, script):
        self.script = script
        self.latin = script in ('en', 'iast')
        self.idx = None
        if not self.latin:
            self.idx = json.load(open(os.path.join(MEDIA, 'text', script, 'index.json'), encoding='utf-8'))

    def size(self, key, h):
        """width of key rendered at height h (image mode)"""
        e = self.idx['map'].get(key)
        return int(round(e[1] * h / float(self.idx['h']))) if e else 0

    def path(self, key):
        e = self.idx['map'].get(key)
        return os.path.join(MEDIA, 'text', self.script, '%s.png' % e[0]) if e else None


class Saver(xbmcgui.WindowDialog):
    W, H = 1280, 720
    app_mode = False      # True when launched from the Programs menu: any key/click closes it
    done = False

    EXIT_ACTIONS = (9, 10, 13, 92)           # parent dir, previous menu, stop, back
    PAGE_ORDER = ('main', 'sank', 'chog')
    NEXT_PAGE = (4, 6)                        # down, page down
    PREV_PAGE = (3, 5)                        # up, page up
    DAY_ACTIONS = {2: 1, 1: -1}               # right = next day, left = previous day
    PICK_ACTIONS = (7,)                       # select/OK = choose a date
    view_ts = None                            # None = live; otherwise the instant (a day's sunrise) being viewed
    want_pick = False
    hint = None
    SETTINGS_ACTIONS = (11, 117)               # info, context menu -> open settings
    want_settings = False

    def onAction(self, action):
        if not self.app_mode:
            return                   # as a screensaver Kodi itself ends it on any input
        aid = action.getId()
        if aid in self.EXIT_ACTIONS:
            if self.viewing_other_day():
                self.go_today()                         # Back from another day returns to today first
            else:
                self.done = True
        elif aid in self.DAY_ACTIONS:
            self.shift_day(self.DAY_ACTIONS[aid])
        elif aid in self.PICK_ACTIONS:
            self.want_pick = True
        elif aid in self.SETTINGS_ACTIONS:
            self.want_settings = True
            self.done = True
        elif (aid in self.NEXT_PAGE or aid in self.PREV_PAGE) and self.cur is not None and self.pages['sank']:
            try:
                i = self.PAGE_ORDER.index(self.page) + (1 if aid in self.NEXT_PAGE else -1)
                self.page = self.PAGE_ORDER[i % len(self.PAGE_ORDER)]
                self.show_page(self.cur, self.page)
            except Exception as e:
                xbmc.log('Panchangam page switch error: %r' % (e,), xbmc.LOGERROR)

    def __init__(self):
        xbmcgui.WindowDialog.__init__(self)
        self.cfg = Config()
        apply_theme(self.cfg)
        self.T = Text(self.cfg.script)
        self.snap = None
        self.day = None
        self.segs = None
        self.cursors = []
        self.b_live = True
        self.next_calc = 0
        self.cur = None                          # view on screen: {'snap','day','pages','bars',...}
        self.cache = {}                          # key ('live' or date ordinal) -> prebuilt hidden view
        self.pending = None                      # date the user asked for, handled by step()
        self.dir = 1
        self._lbl = {}
        self.attached = []                       # page controls currently in the window
        self._att_ids = set()                    # ids of those controls (only these may get setLabel)
        self.clock_on = None
        self.eng = {}                            # key -> (ts, snapshot, day) computed by the worker thread
        self.eng_q = []
        self.eng_lock = threading.Lock()
        self.worker = None
        self.last_min = -1
        self.page = 'main'
        self.page_since = time.time()
        self.pages = {'main': [], 'sank': [], 'chog': []}   # controls of each page, swapped with a fade
        self.target = None
        self.trash = []                          # (remove_at, controls) waiting for their fade-out to finish
        self.bars = []
        self.sk_clock = None
        # background: base colour + diagonal gradient towards the second colour
        self.addControl(xbmcgui.ControlImage(0, 0, self.W, self.H, WHITE, colorDiffuse=BG1))
        self.addControl(xbmcgui.ControlImage(0, 0, self.W, self.H, os.path.join(MEDIA, 'grad.png'), colorDiffuse=BG2))
        # clock controls live for the whole session and belong to the main page
        self.c_date = xbmcgui.ControlLabel(40, 34, 540, 30, '', font='font12', textColor=SOFT, alignment=2)
        self.c_time = xbmcgui.ControlLabel(40, 66, 540, 100, '', font='font_clock', textColor=INK, alignment=2)
        self.c_sec = xbmcgui.ControlLabel(40, 168, 540, 30, '', font='font13', textColor=SOFT, alignment=2)
        self.clock_ctrls = [self.c_date, self.c_time, self.c_sec]
        for c in self.clock_ctrls:
            self.addControl(c)
            self.animate(c)
        self._clock_ids = set(id(c) for c in self.clock_ctrls)
        self._att_ids |= self._clock_ids

    # ---------- helpers ----------
    FADE = 'effect=fade start=%d end=%d time=600'

    def animate(self, c):
        if self.cfg.fade:
            c.setAnimations([('visible', 'effect=fade start=0 end=100 time=700 delay=500'),
                             ('hidden', 'effect=fade start=100 end=0 time=500')])

    def add(self, c):
        self.target.append(c)       # no GUI call here: a page is attached in one batch (addControls) when it is shown
        return c

    def set_shown(self, ctrls, on):
        for c in ctrls:
            c.setVisible(on)

    def word(self, key, x, y, h, color=None, font='font30_title', align='left', maxw=600):
        """Place a name. Returns its width."""
        color = color or INK
        if self.T.latin:
            txt = P.tr(key, self.cfg.script)
            w = min(maxw, int(len(txt) * h * 0.52) + 8)
            ax = {'left': x, 'center': x - w // 2, 'right': x - w}[align]
            self.add(xbmcgui.ControlLabel(ax, y, w, h + 10, txt, font=font, textColor=color))
            return w
        w = self.T.size(key, h)
        p = self.T.path(key)
        if not p:
            return 0
        ax = {'left': x, 'center': x - w // 2, 'right': x - w}[align]
        self.add(xbmcgui.ControlImage(ax, y, w, h, p, colorDiffuse=color))
        return w

    def label(self, key, x, y, h, color=None):
        color = color or SOFT
        if self.T.latin:
            self.add(xbmcgui.ControlLabel(x, y, 300, h + 8, P.LABELS[key][1], font='font12', textColor=color))
            return
        self.word('L#' + key, x, y, h, color)

    def name(self, cat, idx, x, y, h, color=None, font='font30_title', align='left'):
        """Draw a panchangam name: native word image, or Latin text."""
        color = color or INK
        if self.T.latin:
            txt = P.N['tamil_month_en'][idx] if cat == 'tmonth' else P.tr(P.src(cat, idx), self.cfg.script)
            w = int(len(txt) * h * 0.52) + 8
            ax = {'left': x, 'center': x - w // 2, 'right': x - w}[align]
            self.add(xbmcgui.ControlLabel(ax, y, w, h + 10, txt, font=font, textColor=color))
            return w
        return self.word('%s#%d' % (cat, idx), x, y, h, color, align=align)

    # ---------- pages ----------
    def ctime(self, ts, mid, end):
        """Compact time for the day lines: 2:52p, 9:10a, 14:52 (+1 when it falls after midnight)."""
        lt = local(ts)
        if self.cfg.h12:
            t = '%d:%02d%s' % (lt.tm_hour % 12 or 12, lt.tm_min, 'a' if lt.tm_hour < 12 else 'p')
        else:
            t = '%02d:%02d' % (lt.tm_hour, lt.tm_min)
        return t + ('+1' if ts >= end else '')

    def day_line(self, y, kind, sg, now):
        """One anga for the whole day: the header lists every name of the day separated by '|' (bright = running now),
        under it a grey bar (yellow = how far through today we are) with a small tick at each change and its start time."""
        mid, end = sg['start'], sg['end']
        span_s = float(end - mid)
        runs = sg[kind]
        x0 = 640
        by = y + (68 if self.cfg.now_marker == 3 else 60)       # bar top (a little lower when the wheel needs room above it)
        cat = {'tithi': 'tithi', 'pada': 'nak', 'yoga': 'yoga', 'kar': 'karana', 'rashi': 'rashi'}[kind]

        def ident(r):
            if kind == 'pada':
                return (r['idx'] // 4) % 27
            if kind == 'kar':
                return P.karana_of(r['idx'])
            if kind == 'tithi':
                return P.tithi_cat(r['idx'])
            return r['idx'] % 27 if kind == 'yoga' else r['idx'] % 12

        groups = []                                   # consecutive parts with the same name (the four padas of a nakshatra)
        for r in runs:
            if r['end'] <= mid or r['start'] >= end:
                continue
            i = ident(r)
            if groups and groups[-1]['id'] == i:
                groups[-1]['end'] = r['end']
            else:
                groups.append({'id': i, 'start': r['start'], 'end': r['end']})
        def width_at(h):
            tot = 36 * max(0, len(groups) - 1)
            for g in groups:
                if self.T.latin:
                    txt = P.tr(P.src(cat, g['id']), self.cfg.script)
                    tot += int(len(txt) * h * 0.52) + 20
                else:
                    tot += (self.T.size('%s#%d' % (cat, g['id']), h) or 0) + 12
            return tot
        h = 34 if width_at(34) <= 590 else 26          # keep the normal size unless the names would not fit
        font = 'font30_title' if h == 34 else 'font27'
        x = x0
        for k, g in enumerate(groups):
            if k:
                self.add(xbmcgui.ControlLabel(x, y + 18, 24, h + 8, '|', font=font, textColor=SOFT))
                x += 24
            g['color'] = PART_COLORS[k % len(PART_COLORS)]
            x += (self.name(cat, g['id'], x, y + 18, h, g['color'], font=font) or 0) + 12
            if x > 1250:
                break
        self.add(xbmcgui.ControlImage(x0, by, 600, 4, WHITE, colorDiffuse=TRACK))
        for k, g in enumerate(groups):                 # the bar is cut into the same colours as the names above it
            xa = x0 + int(600 * (max(g['start'], mid) - mid) / span_s)
            xb = x0 + int(600 * (min(g['end'], end) - mid) / span_s)
            self.add(xbmcgui.ControlImage(xa, by, max(2, xb - xa - (2 if k < len(groups) - 1 else 0)), 4, WHITE,
                                          colorDiffuse=g.get('color', INK)))
        if self.b_live:                               # yellow / accent colour only ever means "now"
            mode = self.cfg.now_marker
            if mode == 0:                             # a thin line that fills up as the day goes on
                self.add(xbmcgui.ControlImage(x0, by + 5, 600, 2, WHITE, colorDiffuse=TRACK))
                fill = self.add(xbmcgui.ControlImage(x0, by + 5, 1, 2, WHITE, colorDiffuse=SAF))
                self.bars.append((fill, {'start': mid, 'end': end}))
            elif mode == 3:                           # an antique wooden wheel rolling on the bar, a pointer hanging from its hub
                f = max(0.0, min(1.0, (now - mid) / span_s))
                cx = x0 + int(600 * f)
                wheel = xbmcgui.ControlImage(cx - 15, by - 29, 30, 30, os.path.join(MEDIA, 'wheel.gif'))     # animated: the wheel turns
                self.add(wheel)
                self.cursors.append((wheel, by - 29, mid, end, 15))
                ptr = self.add(xbmcgui.ControlImage(cx - 4, by - 14, 8, 17, os.path.join(MEDIA, 'pointer.png')))     # hangs from the hub, tip on the line
                self.cursors.append((ptr, by - 14, mid, end, 4))
            else:                                     # a dot or an arrow sitting on the bar at the current time
                size, img = {1: (12, 'dot.png'), 2: (14, 'arrow.png')}[mode]
                cy = by - size + 1 if mode == 2 else by + 2 - size // 2      # the arrow points down at the bar
                f = max(0.0, min(1.0, (now - mid) / span_s))
                ctl = self.add(xbmcgui.ControlImage(x0 + int(600 * f) - size // 2, cy, size, size, os.path.join(MEDIA, img), colorDiffuse=SAF))
                self.cursors.append((ctl, cy, mid, end, size // 2))
        for prev, r in zip(runs, runs[1:]):
            t = r['start']
            if not (mid < t < end):
                continue
            tx = x0 + int(600 * (t - mid) / span_s)
            self.add(xbmcgui.ControlImage(tx - 1, by - 3, 2, 12, WHITE, colorDiffuse=INK))      # small tick across the bar
            label = ('P%d  %s' % (r['idx'] % 4 + 1, self.ctime(t, mid, end))) if kind == 'pada' else self.ctime(t, mid, end)
            w = int(len(label) * 8.2) + 8
            self.add(xbmcgui.ControlLabel(min(tx + 4, 1262 - w), by + 9, w, 22, label, font='font12', textColor=SOFT))

    def build_main(self, now):
        s, di, cfg = self.snap, self.day, self.cfg
        # moon + tithi under the clock
        self.add(xbmcgui.ControlImage(230, 206, 160, 160, os.path.join(MEDIA, 'moon', '%d.png' % s['tithi']['idx'])))
        self.name('tithi', P.tithi_cat(s['tithi']['idx']), 310, 378, 44, SAF, align='center')
        self.name('paksha', s['paksha'], 310, 430, 28, SOFT, font='font13', align='center')
        self.add(xbmcgui.ControlLabel(40, 476, 540, 30, 'Sunrise %s   ·   Sunset %s' % (fmt_time(di['rise'], cfg.h12, now), fmt_time(di['set'], cfg.h12, now)),
                                      font='font13', textColor=INK, alignment=2))
        # five angas: the current name, then the whole day (midnight to midnight) as a bar plus a list of changes
        sg = self.segs
        rows = [('tithi', 'tithi'), ('nak', 'pada')] + ([('rashi', 'rashi')] if cfg.rashi_mode else []) + [('yoga', 'yoga'), ('karana', 'kar')]
        pitch = (96 if cfg.now_marker == 3 else 92) if len(rows) == 5 else 112
        y = 24 if (cfg.now_marker == 3 and len(rows) == 5) else 30                                          # the weekday is already in the date at the top left
        for key, kind in rows:
            if key == 'rashi':
                self.add(xbmcgui.ControlLabel(640, y, 300, 28, 'Rashi', font='font12', textColor=SOFT))
            else:
                self.label(key, 640, y, 20)
            self.day_line(y, kind, sg, now)
            y += pitch
        # calendar strip
        y = 520
        self.add(xbmcgui.ControlImage(0, y - 10, self.W, 210, WHITE, colorDiffuse=BAND))
        if not s['solar']:
            mcat, midx = 'masa', s['masa']
        elif self.cfg.script in ('ta', 'en', 'iast'):
            mcat, midx = 'tmonth', s['sun_rashi']
        else:
            mcat, midx = 'rashi', s['sun_rashi']
        items = [('samvatsara', ('samvatsara', s['samvatsara'])), ('ayana', ('ayana', s['ayana'])),
                 ('ritu', ('ritu', s['ritu'])), ('masa', (mcat, midx)), ('paksha', ('paksha', s['paksha']))]
        if cfg.rashi_mode == 2:
            items.append(('sunrashi', ('rashi', s['sun_rashi'])))
        x = 40
        colw = (self.W - 80) // len(items)
        for key, val in items:
            if key == 'sunrashi':
                self.add(xbmcgui.ControlLabel(x, y + 6, 300, 30, 'Sun rashi', font='font12', textColor=LILAC))
            else:
                self.label(key, x, y + 6, 22, LILAC)
            self.name(val[0], val[1], x, y + 32, 34 if len(items) == 5 else 30, INK, font='font27')
            x += colw
        if s['adhika'] and not s['solar']:
            self.label('adhika', 40 + 3 * (self.W - 80) // len(items), y + 70, 24, GOLD)
        # periods
        y = 630
        x = 40
        for key, col in (('rahu', KUM), ('yama', 'FFB07AE0'), ('gulika', 'FFA9A3BD'), ('abhijit', GOLD)):
            p = di['periods'][key]
            on = p['start'] <= now < p['end']
            self.add(xbmcgui.ControlImage(x, y + 8, 10, 10, WHITE, colorDiffuse=col))
            if self.T.latin:
                self.add(xbmcgui.ControlLabel(x + 18, y, 270, 26, P.LABELS[key][1] + (' · now' if on else ''),
                                              font='font12', textColor=INK if on else LILAC))
            else:
                w = self.word('L#' + key, x + 18, y - 2, 26, INK if on else LILAC)
                if on:
                    self.add(xbmcgui.ControlLabel(x + 26 + w, y, 80, 26, '· now', font='font12', textColor=INK))
            self.add(xbmcgui.ControlLabel(x + 18, y + 26, 270, 30, '%s – %s' % (fmt_time(p['start'], cfg.h12, now), fmt_time(p['end'], cfg.h12, now)),
                                          font='font13', textColor=INK))
            x += (self.W - 80) // 4

    CHOG_DAY = ['Udveg', 'Chal', 'Labh', 'Amrit', 'Kaal', 'Shubh', 'Rog']
    CHOG_NIGHT = ['Shubh', 'Amrit', 'Chal', 'Rog', 'Kaal', 'Labh', 'Udveg']
    CHOG_GOOD = ('Amrit', 'Shubh', 'Labh')
    CHOG_BAD = ('Udveg', 'Rog', 'Kaal')

    def build_chog(self, now):
        """Choghadiya: eight equal parts of the day (sunrise to sunset) and of the night (sunset to next sunrise)."""
        cfg, di = self.cfg, self.day
        wd = di['vedic_weekday']
        if di['vedic_rise'] == di['rise']:
            rise, sset = di['rise'], di['set']
            nxt = P.day_info(rise + 86400 + 3600, cfg.lat, cfg.lon)['rise']
        else:                                                   # before sunrise: still the previous vedic day
            rise = di['prev_rise']
            sset = P.day_info(rise + 3600, cfg.lat, cfg.lon)['set']
            nxt = di['rise']
        self.add(xbmcgui.ControlLabel(40, 24, 700, 50, 'Choghadiya', font='font30_title', textColor=SAF))
        self.add(xbmcgui.ControlLabel(40, 66, 1200, 26, 'Eight parts of the day and of the night; green is favourable, red is best avoided.',
                                      font='font12', textColor=SOFT))
        cols = ((40, 'Day', rise, sset, self.CHOG_DAY, (3 * wd) % 7), (660, 'Night', sset, nxt, self.CHOG_NIGHT, (2 * wd) % 7))
        for x, title, a, b, names, start in cols:
            self.add(xbmcgui.ControlLabel(x, 100, 560, 30, '%s   %s - %s' % (title, fmt_time(a, cfg.h12, now), fmt_time(b, cfg.h12, now)),
                                          font='font13', textColor=LILAC))
            part = (b - a) / 8.0
            for i in range(8):
                nm = names[(start + i) % 7]
                t0, t1 = a + i * part, a + (i + 1) * part
                on = t0 <= now < t1
                col = 'FF7BD88F' if nm in self.CHOG_GOOD else (KUM if nm in self.CHOG_BAD else INK)
                y = 138 + i * 68
                if on:
                    self.add(xbmcgui.ControlImage(x - 8, y - 4, 580, 60, WHITE, colorDiffuse=BAND))
                self.add(xbmcgui.ControlImage(x, y + 14, 14, 14, WHITE, colorDiffuse=col))
                self.add(xbmcgui.ControlLabel(x + 28, y, 220, 44, nm + (' · now' if on else ''), font='font27', textColor=col))
                self.add(xbmcgui.ControlLabel(x + 300, y + 6, 260, 40, '%s - %s' % (fmt_time(t0, cfg.h12, now), fmt_time(t1, cfg.h12, now)),
                                              font='font13', textColor=INK))

    def build_sank(self, now):
        s = self.snap
        if self.cfg.sank_rise:
            s = P.snapshot(self.day['vedic_rise'] + 60, self.cfg.trad)
        secs = P.sankalpam_lines(s, self.day['vedic_weekday'], self.cfg.place)
        lt = local(now)
        # header: title left, compact clock right, hairline below
        self.label('sk', 60, 28, 34, SAF)
        clock = fmt_time(now, self.cfg.h12)
        self.sk_clock = self.add(xbmcgui.ControlLabel(700, 30, 520, 34, '%s   ·   %s' % (clock, self.cfg.name), font='font13',
                                                      textColor=SOFT, alignment=1))
        self.add(xbmcgui.ControlImage(60, 82, self.W - 120, 1, WHITE, colorDiffuse=TRACK))
        gx, tx, right, h, row = 60, 250, self.W - 60, 28, 38
        y = 104
        for num, (cap, lines) in enumerate(secs):
            # number badge + caption in the left gutter, text flows across the rest of the width
            self.add(xbmcgui.ControlImage(gx, y + 3, 22, 22, os.path.join(MEDIA, 'num.png'), colorDiffuse=SAF))
            self.add(xbmcgui.ControlLabel(gx, y + 2, 22, 22, str(num + 1), font='font10', textColor='FF1B1206', alignment=6))
            if self.T.latin:
                self.add(xbmcgui.ControlLabel(gx + 30, y + 2, tx - gx - 36, 22, cap, font='font10', textColor=SOFT))
            else:
                self.word('L#cap%d' % num, gx + 30, y + 3, 20, SOFT)
            segs = [(t, live) for ln in lines for t, live in ln]
            if self.T.latin:
                # a text box wraps across the width; colour tags keep the live words highlighted
                txt = ' '.join(('[COLOR %s]%s[/COLOR]' % (SAF, P.tr(t, self.cfg.script))) if live
                               else P.tr(t, self.cfg.script) for t, live in segs)
                plain = ' '.join(P.tr(t, self.cfg.script) for t, _ in segs)
                nrows = int(len(plain) * 11.0 / (right - tx)) + 1
                box = self.add(xbmcgui.ControlTextBox(tx, y, right - tx, nrows * row + 6, font='font13', textColor=INK))
                box.setText(txt)
                y += nrows * row
            else:
                x = tx
                for t, live in segs:
                    for wd in t.split(' '):
                        w = self.T.size(wd, h)
                        if x + w > right and x > tx:
                            x, y = tx, y + row
                        pth = self.T.path(wd)
                        if pth:
                            self.add(xbmcgui.ControlImage(x, y, w, h, pth, colorDiffuse=SAF if live else INK))
                        x += w + 9
                y += row
            y += 14
            if num < len(secs) - 1:
                self.add(xbmcgui.ControlImage(gx, y - 8, right - gx, 1, WHITE, colorDiffuse=TRACK))

    # ---------- loop ----------
    # ---------- day views: built hidden, cached, swapped in only when complete ----------
    def today(self):
        lt = local(time.time())
        return datetime.date(lt.tm_year, lt.tm_mon, lt.tm_mday)

    def key_for(self, d):
        return 'live' if d == self.today() else d.toordinal()

    def sunrise_ts(self, d):
        noon = time.mktime((d.year, d.month, d.day, 12, 0, 0, 0, 0, -1))
        return P.day_info(noon, self.cfg.lat, self.cfg.lon)['rise'] + 60      # values at that day's sunrise

    def make_view(self, d, live):
        """Calculate a day and build all its controls (hidden). Does not touch what is on screen."""
        t0 = time.time()
        self.b_live = live                       # which kind of view is being built (not the one on screen)
        pre = None if live else self.eng.get(d.toordinal())
        ts = time.time() if live else (pre[0] if pre else self.sunrise_ts(d))
        saved = (self.snap, self.day, self.bars, self.target, self.pages, self.sk_clock, self.segs, self.cursors)
        try:
            self.snap = pre[1] if pre else P.snapshot(ts, self.cfg.trad)
            self.day = pre[2] if pre else P.day_info(ts, self.cfg.lat, self.cfg.lon)
            self.segs = pre[3] if pre else P.day_segments(ts)
            self.bars, self.sk_clock, self.cursors = [], None, []
            self.pages = {'main': [], 'sank': [], 'chog': []}
            self.target = self.pages['main']
            self.build_main(ts)
            self.target = self.pages['sank']
            self.build_sank(ts)
            self.target = self.pages['chog']
            self.build_chog(ts)
            if live:
                ends = [self.snap[k]['end'] for k in ('tithi', 'nak', 'yoga', 'kar')]
                ends += [t for pr in self.day['periods'].values() for t in (pr['start'], pr['end']) if t > ts]
                ends.append(P.local_midnight(ts + 86400, P.device_offset) + 1)   # new date at midnight
                nxt = min(ends + [ts + 3600])
            else:
                nxt = float('inf')
            xbmc.log('Panchangam: built %s in %.2fs' % (d, time.time() - t0), xbmc.LOGINFO)
            return {'ts': ts, 'live': live, 'date': d, 'snap': self.snap, 'day': self.day, 'pages': self.pages,
                    'bars': self.bars, 'sk': self.sk_clock, 'next': nxt, 'cursors': self.cursors}
        finally:
            self.snap, self.day, self.bars, self.target, self.pages, self.sk_clock, self.segs, self.cursors = saved
            self.target = None

    def show_page(self, view, page):
        """Swap what is on screen in two batched calls: no per-control GUI calls, so no flicker."""
        if self.attached:
            self.removeControls(self.attached)
        self.attached = view['pages'][page]
        self.addControls(self.attached)
        self._att_ids = self._clock_ids | set(id(c) for c in self.attached)
        for c in self.attached:
            self._lbl.pop(id(c), None)           # force a fresh label on the next tick
        on = page == 'main'
        if self.clock_on != on:
            self.clock_on = on
            for c in self.clock_ctrls:
                c.setVisible(on)

    def show_view(self, view):
        self.cur = view
        self.snap, self.day, self.bars, self.sk_clock = view['snap'], view['day'], view['bars'], view['sk']
        self.cursors = view['cursors']
        self.pages = view['pages']
        self.next_calc = view['next']
        self.view_ts = None if view['live'] else view['ts']
        self.last_min = -1
        self.show_page(view, self.page)
        self.tick(time.time() if view['live'] else view['ts'])

    def drop(self, view):
        pass                            # views own plain Python objects; nothing on screen to clean up

    def goto(self, target, busy=False):
        """target is a date. Uses the preloaded view when there is one; otherwise builds it behind a spinner."""
        self.pending = None
        key = self.key_for(target)
        view = self.cache.get(key)
        if view is not None and view['live'] and time.time() >= view['next']:
            self.drop(view)             # stale 'today': rebuild
            del self.cache[key]
            view = None
        if view is None:
            if busy:
                xbmc.executebuiltin('ActivateWindow(busydialognocancel)')
            try:
                view = self.make_view(target, key == 'live')
            finally:
                if busy:
                    xbmc.executebuiltin('Dialog.Close(busydialognocancel)')
            self.cache[key] = view
        self.show_view(view)
        self.evict()

    def evict(self):
        base = self.cur['date'].toordinal()
        for key, v in list(self.cache.items()):
            if v is not self.cur and abs(v['date'].toordinal() - base) > 2:
                self.drop(v)
                del self.cache[key]

    def _worker(self):
        while True:
            with self.eng_lock:
                if not self.eng_q:
                    self.worker = None
                    return
                d = self.eng_q.pop(0)
            try:
                if d.toordinal() not in self.eng:
                    ts = self.sunrise_ts(d)
                    self.eng[d.toordinal()] = (ts, P.snapshot(ts, self.cfg.trad), P.day_info(ts, self.cfg.lat, self.cfg.lon), P.day_segments(ts))
            except Exception as e:
                xbmc.log('Panchangam worker error: %r' % (e,), xbmc.LOGERROR)

    def prefetch(self, dates):
        """Ask the worker thread to do the astronomy for these days, off the main thread."""
        with self.eng_lock:
            for d in dates:
                if d != self.today() and d.toordinal() not in self.eng and d not in self.eng_q:
                    self.eng_q.append(d)
            if self.eng_q and self.worker is None:
                self.worker = threading.Thread(target=self._worker, daemon=True)
                self.worker.start()
        base = self.shown_date().toordinal()
        for k in [k for k in self.eng if abs(k - base) > 4]:
            self.eng.pop(k, None)

    def preload(self):
        """When idle, build the next day on each side in the background (hidden) so stepping is instant."""
        if self.pending is not None or self.cur is None:
            return
        d = self.cur['date']
        self.prefetch([d + datetime.timedelta(days=x) for x in (self.dir, -self.dir, 2 * self.dir, -2 * self.dir)])
        for delta in (self.dir, -self.dir):
            nd = d + datetime.timedelta(days=delta)
            if (datetime.date(1950, 1, 1) <= nd <= datetime.date(2100, 12, 31) and self.key_for(nd) not in self.cache
                    and (self.key_for(nd) == 'live' or nd.toordinal() in self.eng)):     # wait for the worker's result
                self.cache[self.key_for(nd)] = self.make_view(nd, self.key_for(nd) == 'live')
                return              # one per pass, so keys stay responsive

    # ---------- navigation ----------
    def shown_date(self):
        return self.pending if self.pending is not None else (self.cur['date'] if self.cur else self.today())

    def shift_day(self, delta):
        self.dir = delta
        d = self.shown_date() + datetime.timedelta(days=delta)
        self.pending = max(datetime.date(1950, 1, 1), min(datetime.date(2100, 12, 31), d))

    def go_today(self):
        self.pending = self.today()

    def viewing_other_day(self):
        return self.shown_date() != self.today()

    def pick_date(self):
        d = self.shown_date()
        v = xbmcgui.Dialog().numeric(1, 'Go to date (DD/MM/YYYY)', '%02d/%02d/%04d' % (d.day, d.month, d.year))
        try:
            dd, mm, yy = [int(x) for x in v.replace(' ', '').split('/')]
            self.pending = max(datetime.date(1950, 1, 1), min(datetime.date(2100, 12, 31), datetime.date(yy, mm, dd)))
        except Exception:
            pass        # cancelled or not a valid date

    def update_hint(self):
        if self.hint is None:
            self.hint = xbmcgui.ControlLabel(40, 694, self.W - 80, 24, '', font='font12', textColor=SOFT, alignment=2)
            self.addControl(self.hint)
        if self.viewing_other_day():
            d = self.shown_date()
            txt = 'Viewing %s, %d %s %d (values at sunrise)    Left/Right: day    Up/Down: page (clock, sankalpam, choghadiya)    OK: pick date    Back: today' % (
                FULLWD[(d.weekday() + 1) % 7], d.day, MON[d.month - 1], d.year)
        else:
            txt = 'Left/Right: day    Up/Down: page    OK: pick a date    Info: settings    Back: exit'
        if txt != getattr(self, '_hint_txt', None):
            self._hint_txt = txt
            self.hint.setLabel(txt)

    def switch_page(self, now):
        new = 'sank' if self.page == 'main' else 'main'
        self.page = new
        self.show_page(self.cur, new)
        self.page_since = now

    def empty_trash(self, now):
        keep = []
        for at, ctrls in self.trash:
            if now >= at:
                try:
                    self.removeControls(ctrls)
                except Exception:
                    pass
            else:
                keep.append((at, ctrls))
        self.trash = keep

    def setl(self, c, txt):
        """setLabel only when the text really changed (cheaper than touching the GUI every tick)."""
        # never touch a control that is not on screen: Kodi would route the text to whichever
        # window owns that control id, and it showed up on the home screen
        if id(c) not in self._att_ids:
            return
        if self._lbl.get(id(c)) != txt:
            self._lbl[id(c)] = txt
            c.setLabel(txt)

    def tick(self, now):
        lt = local(now)
        if self.view_ts is not None:             # another day: no running clock, only the date
            self.setl(self.c_sec, '')
            self.setl(self.c_time, '')
        elif self.cfg.h12:
            self.setl(self.c_time, '%d:%02d %s' % (lt.tm_hour % 12 or 12, lt.tm_min, 'AM' if lt.tm_hour < 12 else 'PM'))
            self.setl(self.c_sec, '%02d s' % lt.tm_sec)
        else:
            self.setl(self.c_time, '%02d:%02d' % (lt.tm_hour, lt.tm_min))
            self.setl(self.c_sec, '%02d s' % lt.tm_sec)
        self.setl(self.c_date, '%s, %d %s %d  ·  %s' % (FULLWD[(lt.tm_wday + 1) % 7], lt.tm_mday, MON[lt.tm_mon - 1], lt.tm_year, self.cfg.name))
        for ctl, cy, mid, end, half in self.cursors:
            cx = 640 + int(600 * max(0.0, min(1.0, (now - mid) / float(end - mid)))) - half
            if self._lbl.get(id(ctl)) != cx:
                self._lbl[id(ctl)] = cx
                ctl.setPosition(cx, cy)
        for fill, sp in self.bars:
            f = max(0.0, min(1.0, (now - sp['start']) / float(sp['end'] - sp['start'])))
            w = max(1, int(600 * f))
            if self._lbl.get(id(fill)) != w:
                self._lbl[id(fill)] = w
                fill.setWidth(w)
        if self.sk_clock is not None and lt.tm_min != self.last_min:
            self.last_min = lt.tm_min
            self.setl(self.sk_clock, '%s   ·   %s' % (fmt_time(now, self.cfg.h12), self.cfg.name))

    def step(self):
        real = time.time()
        if self.cur is None:
            self.goto(self.today())
        elif self.pending is not None:
            self.goto(self.pending, busy=True)
        elif self.view_ts is None and real >= self.next_calc:
            old = self.cur
            view = self.make_view(self.today(), True)      # only when a value actually changes, never on a timer
            self.cache[self.key_for(self.today())] = view
            self.show_view(view)
            self.drop(old)
            for k, v in list(self.cache.items()):
                if v is old:
                    del self.cache[k]
        now = real if self.view_ts is None else self.view_ts
        if self.view_ts is None and not self.app_mode and self.cfg.show_sank:   # screensaver rotates; the app doesn't
            dur = self.cfg.sank_secs if self.page == 'sank' else self.cfg.main_secs
            if now - self.page_since >= dur:
                self.switch_page(now)
        self.tick(now)
        self.empty_trash(real)
        if self.app_mode:
            self.update_hint()
            self.preload()


class Watcher(xbmc.Monitor):
    def __init__(self):
        xbmc.Monitor.__init__(self)
        self.stop = False

    def onScreensaverDeactivated(self):
        self.stop = True


def run(app=False):
    mon = Watcher()
    while True:
        if app:
            xbmc.executebuiltin('ActivateWindow(busydialognocancel)')   # spinner while we build
        win = None
        try:
            win = Saver()
            win.app_mode = app
            try:
                win.step()      # calculate and build both pages off-screen, so nothing is drawn half-finished
            except Exception as e:
                xbmc.log('Panchangam screensaver error: %r' % (e,), xbmc.LOGERROR)
        finally:
            if app:
                xbmc.executebuiltin('Dialog.Close(busydialognocancel)')
        if win is None:
            return
        win.show()              # only now does the finished page appear (with its fade-in)
        try:
            while not mon.stop and not win.done and not mon.abortRequested():
                try:
                    win.step()
                except Exception as e:  # keep the screensaver alive; log the problem
                    xbmc.log('Panchangam screensaver error: %r' % (e,), xbmc.LOGERROR)
                if win.want_pick:
                    win.want_pick = False
                    win.pick_date()
                if mon.waitForAbort(0.25 if app else 1):
                    break
        finally:
            again = win.want_settings and not mon.abortRequested()
            win.close()
            del win
        if again:
            ADDON.openSettings()    # blocks until closed; the screen is then rebuilt with the new settings
            continue
        break


if __name__ == '__main__':
    run()
