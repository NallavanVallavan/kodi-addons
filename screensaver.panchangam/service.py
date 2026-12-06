# -*- coding: utf-8 -*-
"""Keeps Kodi's screensaver choice in step with this add-on's 'Use as screensaver' setting."""
import json

import xbmc
import xbmcaddon

ADDON = xbmcaddon.Addon()
ID = ADDON.getAddonInfo('id')
DEFAULT_SAVER = 'screensaver.xbmc.builtin.dim'


def rpc(method, params):
    return json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))


def current():
    return rpc('Settings.GetSettingValue', {'setting': 'screensaver.mode'}).get('result', {}).get('value')


class Mon(xbmc.Monitor):
    def onSettingsChanged(self):
        want = xbmcaddon.Addon().getSetting('use_as_screensaver') == 'true'
        if want and current() != ID:
            rpc('Settings.SetSettingValue', {'setting': 'screensaver.mode', 'value': ID})
        elif not want and current() == ID:
            rpc('Settings.SetSettingValue', {'setting': 'screensaver.mode', 'value': DEFAULT_SAVER})


if __name__ == '__main__':
    mon = Mon()
    # make the checkbox reflect what Kodi is actually using (e.g. if it was changed in Kodi's own settings)
    actual = 'true' if current() == ID else 'false'
    if ADDON.getSetting('use_as_screensaver') != actual:
        ADDON.setSetting('use_as_screensaver', actual)
    while not mon.abortRequested():
        if mon.waitForAbort(60):
            break
        actual = 'true' if current() == ID else 'false'
        if xbmcaddon.Addon().getSetting('use_as_screensaver') != actual:
            xbmcaddon.Addon().setSetting('use_as_screensaver', actual)
