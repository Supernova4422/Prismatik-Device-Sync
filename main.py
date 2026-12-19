import argparse
import time
import json

from BoosterSink import BoosterSink
from FloorSink import FloorSink
from PrismatikSource import PrismatikSource
from ThresholdSink import ThresholdSink


def _get_razer_sink(config):
    from RazerSink import RazerSink
    return RazerSink()


def _get_lifx_sink(config):
    from LifxSink import LifxSink
    default_duration_ms = round(1000 / config["RefreshRate"])
    duration_ms = config.get("TransitionDurationMs", default_duration_ms)
    return LifxSink(saturation_min=config["SaturationMin"], duration_ms=duration_ms)


def _get_milight_sink(config):
    from MilightSink import MilightSink
    return MilightSink()


def _get_openrgb_sink(config):
    from OpenRGBSink import OpenRGBSink
    return OpenRGBSink()


SINKS = {
    "razer": _get_razer_sink,
    "lifx": _get_lifx_sink,
    "milight": _get_milight_sink,
    "openrgb": _get_openrgb_sink,
}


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

    sink = SINKS[args.type](config)
    if config["UseThreshold"]:
        sink = ThresholdSink(sink)
    
    sink = BoosterSink(
        sink,
        config["SaturationBoost"],
        config["ValueBoost"]
    )

    sink = FloorSink(
        sink, 
        config["SaturationMin"],
        config["ValueMin_Off"],
        config["ValueMin_On"]
    )

    next_tick = time.monotonic()
    while True:
        if not use_icon or icon.active:
            if source.is_running():
                hsv = source.get_hsv()
                sink.send(*hsv)

        next_tick += delay
        sleep_time = next_tick - time.monotonic()
        if sleep_time > 0:
            time.sleep(sleep_time)
        else:
            next_tick = time.monotonic()

if __name__ == "__main__":
    _main()