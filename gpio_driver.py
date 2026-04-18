#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gpio_driver.py

GPIO control interface using gpiozero + pigpio.

Supports:
  - Setting pin direction (input/output)
  - Pull-up / Pull-down resistors
  - Digital read/write
  - Snapshot for Web UI
  - Initializing pins from config

Note: Uses BCM numbering
"""

from gpiozero import DigitalInputDevice, DigitalOutputDevice
from gpiozero.pins.pigpio import PiGPIOFactory

FACTORY = PiGPIOFactory()

_input_cache = {}
_output_cache = {}

# Raspberry Pi で物理的に pull-up されているピン
FIXED_PULL_UP_PINS = {2, 3}


def _normalize_pull(pull):
    if pull is None:
        return "up"
    pull_l = str(pull).strip().lower()
    if pull_l in ("up", "pullup", "pull-up"):
        return "up"
    if pull_l in ("down", "pulldown", "pull-down"):
        return "down"
    if pull_l in ("none", "float", "floating"):
        return "none"
    return "up"


def setup_input(pin, pull="up"):
    pin = int(pin)
    pull = _normalize_pull(pull)

    if pin in FIXED_PULL_UP_PINS and pull == "down":
        raise ValueError(
            f"GPIO{pin} has a fixed physical pull-up resistor; pull-down is not allowed."
        )

    if pin in _output_cache:
        try:
            _output_cache[pin].close()
        except Exception:
            pass
        del _output_cache[pin]

    if pin in _input_cache:
        try:
            _input_cache[pin].close()
        except Exception:
            pass
        del _input_cache[pin]

    if pull == "up":
        pull_up = True
    elif pull == "down":
        pull_up = False
    else:
        pull_up = None

    device = DigitalInputDevice(pin, pull_up=pull_up, pin_factory=FACTORY)
    _input_cache[pin] = device
    print(f"[GPIO] Pin {pin} set as INPUT (pull={pull})")
    return device


def setup_output(pin, initial_value=0, initial=None):
    pin = int(pin)

    if initial is not None:
        initial_value = initial

    if pin in _input_cache:
        try:
            _input_cache[pin].close()
        except Exception:
            pass
        del _input_cache[pin]

    if pin in _output_cache:
        try:
            _output_cache[pin].close()
        except Exception:
            pass
        del _output_cache[pin]

    device = DigitalOutputDevice(
        pin,
        initial_value=bool(initial_value),
        pin_factory=FACTORY,
    )
    _output_cache[pin] = device
    print(f"[GPIO] Pin {pin} set as OUTPUT ({'HIGH' if int(initial_value) else 'LOW'})")
    return device


def read_gpio(pin):
    pin = int(pin)
    if pin in _input_cache:
        return int(_input_cache[pin].value)
    if pin in _output_cache:
        return int(_output_cache[pin].value)
    raise ValueError(f"Pin {pin} is not initialized.")


def write_gpio(pin, value):
    pin = int(pin)
    if pin not in _output_cache:
        raise ValueError(f"Pin {pin} is not configured as OUTPUT.")

    device = _output_cache[pin]
    if int(value):
        device.on()
    else:
        device.off()
    print(f"[GPIO] Pin {pin} set to {'HIGH' if int(value) else 'LOW'}")


def toggle_gpio(pin):
    pin = int(pin)
    if pin not in _output_cache:
        raise ValueError(f"Pin {pin} is not configured as OUTPUT.")
    device = _output_cache[pin]
    device.toggle()
    return int(device.value)


def get_status(pin):
    pin = int(pin)

    if pin in _input_cache:
        dev = _input_cache[pin]
        pull_state = getattr(dev, "pull_up", None)
        if pull_state is True:
            pull = "UP"
        elif pull_state is False:
            pull = "DOWN"
        else:
            pull = "NONE"
        val = int(dev.value)
        return f"DIR:IN,PULL:{pull},VAL:{val}"

    if pin in _output_cache:
        dev = _output_cache[pin]
        val = int(dev.value)
        return f"DIR:OUT,VAL:{val}"

    raise ValueError(f"Pin {pin} is not configured.")


def get_pin_snapshot(pin):
    pin = int(pin)

    if pin in _input_cache:
        dev = _input_cache[pin]
        pull_state = getattr(dev, "pull_up", None)
        if pull_state is True:
            pull = "up"
        elif pull_state is False:
            pull = "down"
        else:
            pull = "none"
        return {
            "configured": True,
            "dir": "IN",
            "pull": pull,
            "value": int(dev.value),
        }

    if pin in _output_cache:
        dev = _output_cache[pin]
        return {
            "configured": True,
            "dir": "OUT",
            "pull": None,
            "value": int(dev.value),
        }

    return {
        "configured": False,
        "dir": None,
        "pull": None,
        "value": None,
    }


def initialize_pins(watch_pins):
    """
    watch_pins example:
    {
      "17": {"dir": "IN", "pull": "up"},
      "18": {"dir": "OUT", "initial": 0}
    }
    """
    if not isinstance(watch_pins, dict):
        return

    for pin_str, conf in watch_pins.items():
        pin = int(pin_str)
        if not isinstance(conf, dict):
            continue

        direction = str(conf.get("dir", "")).strip().upper()
        if direction == "IN":
            pull = conf.get("pull", "up")
            setup_input(pin, pull=pull)
        elif direction == "OUT":
            initial = conf.get("initial", 0)
            setup_output(pin, initial_value=initial)