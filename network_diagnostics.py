#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
network_diagnostics.py

Performs network diagnostics:
- Detects duplicate IP addresses using arping
- Checks Ethernet link status using ethtool
- Optionally turns on an LED (GPIO) if error is detected

Author: 野村 (nomulabo)
"""

import socket
import subprocess
from gpio_driver import setup_output, write_gpio
from config_loader import load_config

_config = load_config()
LED_PIN = int(_config.get("led_pin", 21))
INTERFACE = _config.get("interface", "eth0")


def get_own_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip


def check_duplicate_ip(ip):
    try:
        result = subprocess.run(
            ["arping", "-c", "3", "-D", "-I", INTERFACE, ip],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5,
        )
        return result.returncode == 0
    except Exception:
        return False


def check_link_down():
    try:
        result = subprocess.run(
            ["ethtool", INTERFACE],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5,
        )
        output = result.stdout.decode(errors="ignore")
        return "Link detected: no" in output
    except Exception:
        return True


def check_and_set_led():
    setup_output(LED_PIN)

    ip = get_own_ip()
    duplicate = check_duplicate_ip(ip)
    link_down = check_link_down()

    if duplicate or link_down:
        write_gpio(LED_PIN, 1)
        print(f"[ALERT] Duplicate IP={duplicate}, Link Down={link_down}")
    else:
        write_gpio(LED_PIN, 0)
        print("[INFO] Network OK")


if __name__ == "__main__":
    check_and_set_led()
