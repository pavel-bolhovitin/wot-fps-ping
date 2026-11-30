# -*- coding: utf-8 -*-
"""The computer's settings the mod reads: the user's Windows time format."""
from gui.mods.sagtary_fps_ping import log

# The user's regional settings in the registry, under HKEY_CURRENT_USER: the short time format (no seconds), the long
# one (with seconds), the AM and the PM markers.
_REGISTRY_KEY = r'Control Panel\International'
_REGISTRY_NAMES = ('sShortTime', 'sTimeFormat', 's1159', 's2359')


def readTimeSettings():
    # {name: value} of the _REGISTRY_NAMES that exist; {} if the registry cannot be read (not Windows).
    try:
        import _winreg
        values = {}
        key = _winreg.OpenKey(_winreg.HKEY_CURRENT_USER, _REGISTRY_KEY)
        try:
            for name in _REGISTRY_NAMES:
                try:
                    values[name] = _winreg.QueryValueEx(key, name)[0]
                except EnvironmentError:
                    pass
        finally:
            _winreg.CloseKey(key)
    except Exception:
        log.exception('cannot read the Windows time format, using 24-hour')
        return {}
    log.event('out', '_winreg.QueryValueEx', **values)
    return values
