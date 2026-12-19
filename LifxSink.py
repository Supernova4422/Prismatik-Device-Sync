from HSVSink import HSVSink
import os
import json
from lifxlan import LifxLAN, Light

def _get_bulb(mac_address=None, ip_address=None) -> Light:
    if mac_address and ip_address:
        return Light(mac_address, ip_address)
    lifxlan = LifxLAN()
    configFilepath = "lifxConfig.json"
    if os.path.exists(configFilepath):
        with open(configFilepath, 'r') as f:
            config = json.load(f)[0]
            if config.get('mac_address') and config.get('ip_address'):
                return Light(config['mac_address'], config['ip_address'])
    return lifxlan.get_color_lights()[0]


class LifxSink(HSVSink):
    def __init__(self, saturation_min: float = 0.20, duration_ms: int = 0, mac_address=None, ip_address=None) -> None:
        self.bulb = _get_bulb(mac_address, ip_address)
        self.bulb.set_power(True, rapid=True)
        self._is_on = True
        self._kelvin_range = [self.bulb.get_min_kelvin() + 1500, self.bulb.get_max_kelvin()]
        self._last_kelvin = 0
        self._saturation_min = saturation_min
        self._duration_ms = max(0, int(duration_ms))
        self._last_color = None

    def reset_cache(self) -> None:
        self._last_color = None
        self._is_on = False

    def _saturation_to_kelvin(self, saturation: float) -> float:
        if self._saturation_min <= 0:
            return 1.0 if saturation > 0 else 0.0
        return min(1.0, pow(saturation / self._saturation_min, 2))

    def _hue_to_kelvin(self, hue: float) -> float:
        return -abs(0.5 - hue) + 0.5

    def _get_kelvin(self, hue: float, saturation: float, value: float) -> int:
        kelvin_val = self._kelvin_range[1]

        hue_multiplier = self._hue_to_kelvin(hue)
        sat_multiplier = self._saturation_to_kelvin(saturation)
        multiplier = hue_multiplier + (1 - sat_multiplier)
        multiplier = max(multiplier, 0)
        multiplier = min(multiplier, 1)

        kelvin_range = self._kelvin_range[1] - self._kelvin_range[0]
        new_kelvin_val = self._kelvin_range[0] + (multiplier * kelvin_range)
        kelvin_val = new_kelvin_val
        self._last_kelvin = round(kelvin_val)
        return self._last_kelvin

    def send(self, hue: float, saturation: float, value: float) -> None:
        max_val = 65535
        if value == 0:
            if self._is_on:
                self.bulb.set_power(False, rapid=True)
                self._is_on = False
            return

        current_set = (
            round(hue * max_val),
            round(saturation * max_val),
            round(value * max_val),
            self._get_kelvin(hue, saturation, value),
        )
        # (5461, 18724, 25700, 3500)
        if current_set != self._last_color:
            self.bulb.set_color(current_set, duration=self._duration_ms, rapid=True)
            self._last_color = current_set

        if not self._is_on:
            self.bulb.set_power(True, rapid=True)
            self._is_on = True
