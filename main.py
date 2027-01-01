import argparse
import time
import json

from BoosterSink import BoosterSink
from FloorSink import FloorSink
from PrismatikSource import PrismatikSource
from ThresholdSink import ThresholdSink


def _get_razer_sink():
    from RazerSink import RazerSink
    return RazerSink()


def _get_lifx_sink():
    from LifxSink import LifxSink
    return LifxSink()


def _get_milight_sink():
    from MilightSink import MilightSink
    return MilightSink()


def _get_openrgb_sink():
    from OpenRGBSink import OpenRGBSink
    return OpenRGBSink()


SINKS = {
    "razer": _get_razer_sink,
    "lifx": _get_lifx_sink,
    "milight": _get_milight_sink,
    "openrgb": _get_openrgb_sink,
}


def build_sink(device_sink, config):
    sink = device_sink
    if config["UseThreshold"]:
        sink = ThresholdSink(sink)

    sink = FloorSink(
        sink,
        config["SaturationMin"],
        config["ValueMin_Off"],
        config["ValueMin_On"]
    )

    sink = BoosterSink(
        sink,
        config["SaturationBoost"],
        config["ValueBoost"]
    )

    return sink


def _main():
    time.sleep(10)  # Wait for Prismatik to start
    with open("config.json", "r") as f:
        config = json.load(f)

    use_icon = config["UseIcon"]
    if use_icon:
        from icon import StartIcon
        icon = StartIcon()

    delay = 1 / config["RefreshRate"]
    source = PrismatikSource()
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--type",
        choices= SINKS.keys(),
        help="Type of device to sync")
    args = parser.parse_args()

    sink = build_sink(SINKS[args.type](), config)

    while True:
        if use_icon and not icon.active:
            continue

        if source.is_running():
            hsv = source.get_hsv()
            sink.send(*hsv)

        time.sleep(delay)

if __name__ == "__main__":
    _main()