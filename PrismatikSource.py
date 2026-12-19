from HSVSource import HSVSource
from typing import Optional, Tuple
import socket
import itertools
import statistics
import colorsys
import os
import json
import time
from operator import itemgetter


class PrismatikSource(HSVSource):
    def __init__(
        self,
        gamma_correction: float = 2.2,
        host: str = "127.0.0.1",
        port: int = 3636,
        timeout: float = 2.0,
        initial_retry_delay: float = 1.0,
        max_retry_delay: float = 10.0,
    ):
        self._host = host
        self._port = port
        self._timeout = timeout
        self._initial_retry_delay = initial_retry_delay
        self._max_retry_delay = max_retry_delay
        self._retry_delay = initial_retry_delay
        self._next_retry_at = 0.0
        self._connection: Optional[socket.socket] = None
        self._reader = None

        self._gamma_correction = gamma_correction
        self._led_start = None
        self._led_end = None

        configFilepath = "PrismatikConfig.json"
        if os.path.exists(configFilepath):
            with open(configFilepath, 'r') as f:
                config = json.load(f)
                self._led_start = config.get("LedStart")
                self._led_end = config.get("LedEnd")
                self._gamma_correction = float(config.get("GammaCorrection", gamma_correction))

    def close(self) -> None:
        if self._reader is not None:
            try:
                self._reader.close()
            except OSError:
                pass
            self._reader = None
        if self._connection is not None:
            try:
                self._connection.close()
            except OSError:
                pass
            self._connection = None

    def _schedule_reconnect(self) -> None:
        self.close()
        self._next_retry_at = time.monotonic() + self._retry_delay
        self._retry_delay = min(self._retry_delay * 2, self._max_retry_delay)

    def _ensure_connected(self) -> bool:
        if self._connection is not None and self._reader is not None:
            return True
        if time.monotonic() < self._next_retry_at:
            return False
        try:
            conn = socket.create_connection((self._host, self._port), timeout=self._timeout)
            reader = conn.makefile("r", encoding="utf-8", newline="\n")
            banner = reader.readline()
            if not banner:
                reader.close()
                conn.close()
                raise ConnectionError("Prismatik closed connection during handshake")
            self._connection = conn
            self._reader = reader
            self._retry_delay = self._initial_retry_delay
            self._next_retry_at = 0.0
            return True
        except OSError:
            self._schedule_reconnect()
            return False

    def _send_command(self, command: str) -> Optional[str]:
        if not self._ensure_connected():
            return None
        try:
            self._connection.sendall(f"{command}\n".encode("utf-8"))
            line = self._reader.readline()
            if not line:
                self._schedule_reconnect()
                return None
            return line.strip()
        except OSError:
            self._schedule_reconnect()
            return None

    def is_running(self) -> bool:
        data = self._send_command("getstatus")
        return data == "status:on"

    def _get_leds(self):
        """Get leds from prismatik."""
        line = self._send_command("getcolors")
        if not line or ":" not in line:
            return None
        string = line.split(":", 1)[1].strip().rstrip(";")
        if not string:
            return None
        entries = map(
            itemgetter(1),
            map(str.split, (p for p in string.split(";") if p), itertools.repeat("-")),
        )

        sliced = tuple(
            map(
                str.split,
                itertools.islice(entries, self._led_start, self._led_end),
                itertools.repeat(","),
            )
        )
        if not sliced:
            return None
        return zip(*sliced)

    def get_hsv(self) -> Optional[Tuple[float, float, float]]:
        """
        Returns HSV. Get the average color of every led, by averaging the RGB values.

        Gamma_correction is what gamma correction to apply. "1.0" means none.
        """
        leds = self._get_leds()
        if leds is None:
            return None
        r, g, b = leds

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
