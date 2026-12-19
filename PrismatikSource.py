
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

    def _get_leds(self):
        """Get leds from prismatik."""
        self._connection.send(str.encode("getcolors\n"))
        data = self._connection.recv(8192)
        string = data.decode().split(":", 1)[1][:-3]
        entries = map(
            itemgetter(1), map(str.split, string.split(";"), itertools.repeat("-"))
        )

        return zip(
            *(tuple(
                map(
                    str.split,
                    itertools.islice(entries, self._led_start, self._led_end),
                    itertools.repeat(","),
                )
            ))
        )


    def get_hsv(self) -> Tuple[float, float, float]:
        """
        Returns HSV. Get the average color of every led, by averaging the RGB values.

        Gamma_correction is what gamma correction to apply. "1.0" means none.
        """
        r, g, b = self._get_leds()

        def _mean_channel(values) -> float:
            nums = [max(0, min(255, int(v))) for v in values]
            if self._gamma_correction == 1.0:
                return statistics.mean(nums) / 255.0
            linear_mean = statistics.mean((v / 255.0) ** self._gamma_correction for v in nums)
            return linear_mean ** (1.0 / self._gamma_correction)

        r_mean = _mean_channel(r)
        g_mean = _mean_channel(g)
        b_mean = _mean_channel(b)

        h, s, v = colorsys.rgb_to_hsv(r_mean, g_mean, b_mean)
        return h, s, v
