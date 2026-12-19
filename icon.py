import json
import os
import threading
import pystray
from pystray import MenuItem as item
from PIL import Image

class trayIcon:
    def __init__(self, zones=None, state_file="state.json", on_toggle=None):
        self._zones = list(zones) if zones else []
        self._state_file = state_file
        self._on_toggle = on_toggle
        saved = {}
        if os.path.exists(state_file):
            try:
                saved = json.load(open(state_file))
            except (OSError, json.JSONDecodeError):
                pass
        self._states = {n: bool(saved.get(n, True)) for n in self._zones}
        self.active = any(self._states.values()) if self._zones else bool(saved.get("_global", True))
        self.icon = None
        self.offico = Image.open("off.ico")
        self.onico = Image.open("on.ico")

    def is_active(self, name):
        return self._states.get(name, True)

    def _save(self):
        data = self._states if self._zones else {"_global": self.active}
        try:
            with open(self._state_file, "w") as f:
                json.dump(data, f)
        except OSError:
            pass
        if self.icon:
            self.icon.icon = self.onico if self.active else self.offico

    def _set_zone(self, name, enabled):
        prev = self._states.get(name)
        self._states[name] = enabled
        self.active = any(self._states.values())
        self._save()
        if prev != enabled and self._on_toggle:
            self._on_toggle(name, enabled)

    # Define a function for quit the window
    def off(self, *args):
        if self._zones:
            for n in self._zones:
                self._set_zone(n, False)
            return
        self.active = False
        self._save()

    # Define a function to show the window again
    def on(self, *args):
        if self._zones:
            for n in self._zones:
                self._set_zone(n, True)
            return
        self.active = True
        self._save()

    def toggle(self, *args):
        if self.active:
            self.off(args)
        else:
            self.on(args)

    def run(self):
        image = self.onico if self.active else self.offico
        if self._zones:
            def _toggle(n):
                return lambda ic, it: self._set_zone(n, not self.is_active(n))
            def _checked(n):
                return lambda it: self.is_active(n)
            items = [
                item(n, _toggle(n), checked=_checked(n))
                for n in self._zones
            ] + [pystray.Menu.SEPARATOR, item('All On', self.on), item('All Off', self.off)]
            menu = pystray.Menu(*items)
        else:
            menu = (item('On', self.on), item('Off', self.off), item('Toggle', self.toggle, default=True))

        self.icon = pystray.Icon("name", image, "Use LIFX switch", menu)
        self.icon.run()

def threaded_function(instance):
    instance.run()

def StartIcon(zones=None, state_file="state.json", on_toggle=None):
    instance = trayIcon(zones=zones, state_file=state_file, on_toggle=on_toggle)
    threading.Thread(target=threaded_function, args=(instance,), daemon=True).start()
    return instance