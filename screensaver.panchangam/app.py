# -*- coding: utf-8 -*-
"""Programs-menu launcher for the Panchangam Clock: open it on demand, or set it as the screensaver."""
import json

import xbmc
import xbmcaddon
import xbmcgui

ADDON = xbmcaddon.Addon()
ID = ADDON.getAddonInfo('id')
NAME = ADDON.getAddonInfo('name')


def rpc(method, params):
    return json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))


def is_screensaver():
    r = rpc('Settings.GetSettingValue', {'setting': 'screensaver.mode'})
    return r.get('result', {}).get('value') == ID


def set_screensaver(on):
    rpc('Settings.SetSettingValue', {'setting': 'screensaver.mode', 'value': ID if on else 'screensaver.xbmc.builtin.dim'})


def menu():
    while True:
        on = is_screensaver()
        items = ['Start now',
                 '[%s] Use as screensaver' % ('x' if on else ' '),
                 'Settings',
                 'Exit']
        i = xbmcgui.Dialog().select(NAME, items)
        if i == 0:
            import default
            default.run(app=True)
        elif i == 1:
            set_screensaver(not on)
        elif i == 2:
            ADDON.openSettings()
        else:
            return


if __name__ == '__main__':
    menu()
