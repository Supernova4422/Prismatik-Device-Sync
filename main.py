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


def _get_lifx_sink(config, device=None):
    from LifxSink import LifxSink
    default_duration_ms = round(1000 / config["RefreshRate"])
    duration_ms = config.get("TransitionDurationMs", default_duration_ms)
    device = device or {}
    return LifxSink(
        saturation_min=config["SaturationMin"],
        duration_ms=duration_ms,
        mac_address=device.get("mac_address"),
        ip_address=device.get("ip_address"),
    )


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


def _wrap_sink(cfg, device_type, device=None):
    raw = SINKS[device_type](cfg, device) if device_type == "lifx" else SINKS[device_type](cfg)
    sink = ThresholdSink(raw) if cfg["UseThreshold"] else raw
    sink = BoosterSink(sink, cfg["SaturationBoost"], cfg["ValueBoost"])
    sink = FloorSink(sink, cfg["SaturationMin"], cfg["ValueMin_Off"], cfg["ValueMin_On"])
    return raw, sink


def _main():
    time.sleep(10)  # Wait for Prismatik to start
    with open("config.json", "r") as f:
        config = json.load(f)

    delay = 1 / config["RefreshRate"]
    source = PrismatikSource()
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--type",
        choices=SINKS.keys(),
        default="lifx",
        help="Type of device to sync")
    args = parser.parse_args()

    zones = []
    if "zones" in config:
        base = {**config, **config.get("defaults", {})}
        for z in config["zones"]:
            if not z.get("enabled", True):
                continue
            cfg = {**base, **z}
            pairs = [_wrap_sink(cfg, cfg.get("type", args.type), d) for d in (cfg.get("devices") or [None])]
            zones.append((cfg["name"], cfg.get("led_start"), cfg.get("led_end"), cfg.get("GammaCorrection"), pairs))
    else:
        zones.append((None, None, None, None, [_wrap_sink(config, args.type)]))

    use_icon = config["UseIcon"]
    icon = None
    if use_icon:
        from icon import StartIcon
        by_name = {name: pairs for name, _, _, _, pairs in zones if name}
        def _on_toggle(name, on):
            if on:
                for raw, _ in by_name.get(name, []):
                    if hasattr(raw, "reset_cache"):
                        raw.reset_cache()
        icon = StartIcon(zones=list(by_name) or None, on_toggle=_on_toggle) if by_name else StartIcon()

    next_tick = time.monotonic()
    while True:
        active = [z for z in zones if not icon or (icon.is_active(z[0]) if z[0] else icon.active)]
        if active and source.is_running():
            leds = source.get_leds()
            for name, start, end, gamma, pairs in active:
                hsv = source.get_hsv(leds=leds, start=start, end=end, gamma_correction=gamma)
                if hsv is None:
                    continue
                for _, sink in pairs:
                    try:
                        sink.send(*hsv)
                    except Exception as exc:
                        print(f"[{name or args.type}] send failed: {exc}")

        next_tick += delay
        sleep_time = next_tick - time.monotonic()
        if sleep_time > 0:
            time.sleep(sleep_time)
        else:
            next_tick = time.monotonic()

if __name__ == "__main__":
    _main()