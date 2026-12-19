"""wrap a bulb around this to prevent it always sending"""
from ctypes.wintypes import RGB
from HSVSink import HSVSink
import operator


def _hue_delta(a: float, b: float) -> float:
    diff = abs(a - b) % 1.0
    return min(diff, 1.0 - diff)


class ThresholdSink(HSVSink):
    def __init__(self, rgbSink: HSVSink):
        self._thresholds = 0.02, 0.02, 0.02

        self._gamma = 1.0
        self._min_brightness = 0.05

        # Bring this out perhaps.
        self._min_brightness_if_off = self._min_brightness * 3
        self._rgbSink = rgbSink
        self.max_val = 65535
        # max_val = 65535
        # is_off = True
        self._prev_hue = 0
        self._prev_sat = 0
        self._prev_val = 0
        self._is_off = False
        self._last_set = 0, 0, 0


    def send(self, hue: float, saturation: float, value: float) -> None:
        current_set = [hue, saturation, value]

        deltas = (
            _hue_delta(self._last_set[0], current_set[0]),
            abs(self._last_set[1] - current_set[1]),
            abs(self._last_set[2] - current_set[2]),
        )
        if any(map(operator.gt, deltas, self._thresholds)):
            self._last_set = current_set
            self._rgbSink.send(*current_set)
