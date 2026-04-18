#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
config_loader.py

Loads configuration from config.json for the LeXI project.
Includes hostname format validation and watch-pin normalization.

Author: 野村 (nomulabo)
"""

import json
import os
import re
from copy import deepcopy

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULT_CONFIG = {
    "hostname": "lexi-device",
    "http_port": 8080,
    "scpi_port": 5025,
    "led_pin": 21,
    "interface": "eth0",
    "model": "LeXI-01",
    "fw_version": "1.0.0",
    "serial": "SN001",
    "lxi_class": "LXI Class C v1.6",
    "watch_pins": {
        "17": {"dir": "IN", "pull": "up"},
        "18": {"dir": "OUT", "initial": 0},
    },
}


def validate_hostname(name):
    if len(name) > 15:
        print(f"[WARN] Hostname '{name}' exceeds 15 characters.")
        return False
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9\-]{0,14}$", name):
        print(f"[WARN] Hostname '{name}' does not match recommended format.")
        return False
    return True


def normalize_watch_pins(raw_watch_pins):
    normalized = {}

    if not isinstance(raw_watch_pins, dict):
        return normalize_watch_pins(DEFAULT_CONFIG["watch_pins"])

    for pin_key, spec in raw_watch_pins.items():
        try:
            pin = int(pin_key)
        except (TypeError, ValueError):
            print(f"[WARN] Invalid watch pin key: {pin_key}")
            continue

        if isinstance(spec, str):
            spec = {"dir": spec}
        elif not isinstance(spec, dict):
            print(f"[WARN] Invalid watch pin spec for GPIO {pin}: {spec}")
            continue

        direction = str(spec.get("dir", "IN")).upper()
        if direction not in {"IN", "OUT"}:
            print(f"[WARN] Invalid direction for GPIO {pin}: {direction}. Falling back to IN")
            direction = "IN"

        entry = {"dir": direction}
        if direction == "IN":
            pull = str(spec.get("pull", "up")).lower()
            if pull not in {"up", "down"}:
                print(f"[WARN] Invalid pull for GPIO {pin}: {pull}. Falling back to 'up'")
                pull = "up"
            entry["pull"] = pull
        else:
            entry["initial"] = 1 if int(spec.get("initial", 0)) else 0

        normalized[pin] = entry

    if not normalized:
        return normalize_watch_pins(DEFAULT_CONFIG["watch_pins"])

    return normalized


def load_config():
    config = deepcopy(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, dict):
                config.update(loaded)
    except Exception as e:
        print(f"[ERROR] Failed to load config: {e}")

    hostname = config.get("hostname", "")
    if not validate_hostname(hostname):
        print("[INFO] Falling back to default hostname: 'lexi-device'")
        config["hostname"] = "lexi-device"

    config["watch_pins"] = normalize_watch_pins(config.get("watch_pins"))
    return config
