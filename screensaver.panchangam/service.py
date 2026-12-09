# -*- coding: utf-8 -*-
"""Background service: (1) keeps Kodi's screensaver choice in step with the 'Use as screensaver' setting,
(2) plays a chosen audio file (e.g. a mantra) shortly before sunrise and/or sunset."""
import json
import os
import sys
import time

import xbmc
import xbmcaddon
import xbmcvfs

ADDON = xbmcaddon.Addon()
ID = ADDON.getAddonInfo('id')
DEFAULT_SAVER = 'screensaver.xbmc.builtin.dim'
sys.path.insert(0, os.path.join(ADDON.getAddonInfo('path'), 'resources', 'lib'))
import panchang as P  # noqa: E402


def rpc(method, params):
    return json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))


def current():
    return rpc('Settings.GetSettingValue', {'setting': 'screensaver.mode'}).get('result', {}).get('value')


def cfg():
    return xbmcaddon.Addon()


class Mon(xbmc.Monitor):
    def onSettingsChanged(self):
        want = cfg().getSetting('use_as_screensaver') == 'true'
        if want and current() != ID:
            rpc('Settings.SetSettingValue', {'setting': 'screensaver.mode', 'value': ID})
        elif not want and current() == ID:
            rpc('Settings.SetSettingValue', {'setting': 'screensaver.mode', 'value': DEFAULT_SAVER})


_loc = {'t': 0, 'v': None}


def location():
    """(lat, lon), refreshed hourly; same rules as the screen (own coordinates > IP detection > chosen city)."""
    if time.time() - _loc['t'] > 3600 or _loc['v'] is None:
        try:
            import default
            c = default.Config()
            _loc['v'] = (c.lat, c.lon)
            _loc['t'] = time.time()
        except Exception as e:
            xbmc.log('Panchangam service: location failed: %r' % (e,), xbmc.LOGWARNING)
    return _loc['v']


played = set()


def check_mantra():
    a = cfg()
    if a.getSetting('mantra_on') != 'true':
        return
    path = a.getSetting('mantra_file')
    loc = location()
    if not path or not loc or not xbmcvfs.exists(path):
        return
    try:
        lead = int(float(a.getSetting('mantra_lead') or 60))
    except ValueError:
        lead = 60
    now = time.time()
    di = P.day_info(now, loc[0], loc[1])
    events = []
    if a.getSetting('mantra_rise') != 'false':
        events.append(('rise', di['rise']))
    if a.getSetting('mantra_set') != 'false':
        events.append(('set', di['set']))
    for name, t in events:
        key = (name, int(t))
        if key in played or not (t - lead <= now < t + 60):
            continue
        played.add(key)
        if a.getSetting('mantra_idle') != 'false' and xbmc.Player().isPlaying():
            xbmc.log('Panchangam: %s mantra skipped, something is playing' % name, xbmc.LOGINFO)
            continue
        vol = a.getSetting('mantra_vol')
        if vol:
            rpc('Application.SetVolume', {'volume': max(0, min(100, int(float(vol))))})
        xbmc.log('Panchangam: playing mantra before %s' % name, xbmc.LOGINFO)
        xbmc.Player().play(path)
    for k in [k for k in played if k[1] < now - 86400]:
        played.discard(k)


if __name__ == '__main__':
    mon = Mon()
    actual = 'true' if current() == ID else 'false'
    if ADDON.getSetting('use_as_screensaver') != actual:
        ADDON.setSetting('use_as_screensaver', actual)
    tick = 0
    while not mon.abortRequested():
        try:
            check_mantra()
            if tick % 4 == 0:        # screensaver sync about once a minute
                actual = 'true' if current() == ID else 'false'
                if cfg().getSetting('use_as_screensaver') != actual:
                    cfg().setSetting('use_as_screensaver', actual)
        except Exception as e:
            xbmc.log('Panchangam service error: %r' % (e,), xbmc.LOGERROR)
        tick += 1
        if mon.waitForAbort(15):
            break
