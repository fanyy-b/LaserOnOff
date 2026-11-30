"""Pair LaserOnOff with LightBurn's local REST API."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"


def main():
    if not CONFIG_PATH.exists():
        print("config.json not found. Run install.bat and configure MQTT first.")
        return 1
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    base_url = config.get("lightburn", {}).get("base_url", "http://127.0.0.1:19520").rstrip("/")
    print("Make sure LightBurn 2.2+ is running on this same Windows computer.")
    print("A LightBurn authorization dialog will appear. Grant only the 'state' capability.")
    input("Press Enter to request pairing...")
    try:
        response = requests.post(
            f"{base_url}/api/connect",
            json={"application_name": "LaserOnOff", "capabilities": ["state"]},
            timeout=35,
        )
        response.raise_for_status()
        payload = response.json()
        secret = payload.get("secret")
        if not secret:
            raise RuntimeError("LightBurn did not return a shared secret")
        config.setdefault("lightburn", {})["secret"] = secret
        CONFIG_PATH.write_text(
            json.dumps(config, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print("Pairing successful. Secret saved to app/config.json (never commit this file).")
        return 0
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        print(f"Pairing failed: {exc}")
        print("Check LightBurn version, local API port 19520, and approve the dialog within 30 seconds.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
