
from HSVSource import HSVSource
from typing import Tuple
import socket
import itertools
import socket
import statistics
import colorsys
import os
import json
from operator import itemgetter


class PrismatikSource(HSVSource):
    def __init__(self, gamma_correction: float = 2.2):
        self._connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._connection.connect(("127.0.0.1", 3636))
        self._connection.recv(8192)

        self._gamma_correction = gamma_correction

        configFilepath = "PrismatikConfig.json"
        if os.path.exists(configFilepath):
            with open(configFilepath, 'r') as f:
                config = json.load(f)
                self._led_start = config["LedStart"]
                self._led_end = config["LedEnd"]
                self._gamma_correction = float(config.get("GammaCorrection", gamma_correction))

    def is_running(self) -> bool:
        self._connection.send(str.encode("getstatus\n"))
        data: str = self._connection.recv(8192).decode().strip()
        return data == "status:on"

    def get_leds(self):
        """Get all LED RGB tuples from prismatik."""
        self._connection.send(str.encode("getcolors\n"))
        data = self._connection.recv(8192)
        string = data.decode().split(":", 1)[1].strip().rstrip(";")
        entries = map(
            itemgetter(1), map(str.split, filter(None, string.split(";")), itertools.repeat("-"))
        )
        return [tuple(map(int, e.split(","))) for e in entries]

    def get_hsv(self, leds=None, start=None, end=None, gamma_correction=None) -> Tuple[float, float, float]:
        """
        Returns HSV. Get the average color of every led, by averaging the RGB values.

        Gamma_correction is what gamma correction to apply. "1.0" means none.
        """
        if leds is None:
            leds = self.get_leds()
        start = self._led_start if start is None else start
        end = self._led_end if end is None else end
        sliced = leds[start:end]
        if not sliced:
            return None
        gamma = self._gamma_correction if gamma_correction is None else gamma_correction

        def _mean_channel(idx) -> float:
            nums = [max(0, min(255, led[idx])) for led in sliced]
            if gamma == 1.0:
                return statistics.mean(nums) / 255.0
            return statistics.mean((v / 255.0) ** gamma for v in nums) ** (1.0 / gamma)

        return colorsys.rgb_to_hsv(_mean_channel(0), _mean_channel(1), _mean_channel(2))
