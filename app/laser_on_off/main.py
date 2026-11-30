"""LaserOnOff application entry point."""
from __future__ import annotations

import json
import logging
import signal
import sys
import time
from pathlib import Path

from .controller import PowerController
from .lightburn import LightBurnClient, LightBurnError
from .mqtt_output import MqttOutput

APP_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = APP_DIR / "config.json"
LOG_PATH = APP_DIR / "laser_on_off.log"


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Missing {CONFIG_PATH}. Copy config.example.json to config.json and configure it."
        )
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    for section, keys in {
        "lightburn": ("base_url", "secret"),
        "mqtt": ("host", "topic"),
        "automation": ("poll_interval_seconds", "cooldown_seconds", "completion_min_progress"),
    }.items():
        if section not in config or any(key not in config[section] for key in keys):
            raise ValueError(f"Missing configuration: {section} / {keys}")
    if not config["lightburn"]["secret"]:
        raise ValueError("LightBurn secret is empty. Run pair-lightburn.bat first.")
    return config


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
        ],
    )
    config = load_config()
    lb_cfg = config["lightburn"]
    mqtt_cfg = config["mqtt"]
    auto = config["automation"]

    lightburn = LightBurnClient(
        lb_cfg["base_url"], lb_cfg["secret"], float(lb_cfg.get("timeout_seconds", 3))
    )
    mqtt_output = MqttOutput(mqtt_cfg)
    controller = PowerController(
        mqtt_output,
        auto["cooldown_seconds"],
        auto["completion_min_progress"],
    )

    stop = False

    def request_stop(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, request_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, request_stop)

    interval = max(0.2, float(auto["poll_interval_seconds"]))
    logging.info("Starting LaserOnOff; LightBurn API=%s", lb_cfg["base_url"])
    logging.info("MQTT broker=%s:%s topic=%s", mqtt_cfg["host"], mqtt_cfg.get("port", 1883), mqtt_cfg["topic"])
    mqtt_output.start()

    try:
        # Initial valid snapshot establishes state. If a job is already active,
        # controller sends ON. An initial idle never sends OFF.
        try:
            state, progress = lightburn.snapshot()
            logging.info("Initial LightBurn state=%s progress=%s", state, progress)
            controller.on_snapshot(state, progress)
        except LightBurnError as exc:
            logging.error("Initial LightBurn API read failed: %s", exc)

        while not stop:
            try:
                state, progress = lightburn.snapshot()
                controller.on_snapshot(state, progress)
            except LightBurnError as exc:
                logging.error("LightBurn API read failed; no OFF will be sent: %s", exc)
                controller.on_api_error()
            mqtt_output.flush()
            time.sleep(interval)
    finally:
        logging.info("Stopping LaserOnOff. Outlet state is intentionally left unchanged.")
        mqtt_output.close()


if __name__ == "__main__":
    main()
