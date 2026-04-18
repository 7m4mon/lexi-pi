#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
web_interface.py

Web UI with WebSocket for Raspberry Pi 40-pin header GPIO monitoring and control.
"""

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import asyncio
import json
import os

from gpio_driver import (
    setup_input,
    setup_output,
    read_gpio,
    write_gpio,
    toggle_gpio,
    get_pin_snapshot,
)
from config_loader import load_config

BASE_DIR = os.path.dirname(__file__)

app = FastAPI()
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
TEMPLATES = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
CONFIG = load_config()

PHYSICAL_HEADER_ROWS = [
    (1, "3V3", None, "power", 2, "5V", None, "power"),
    (3, "GPIO2", 2, "gpio", 4, "5V", None, "power"),
    (5, "GPIO3", 3, "gpio", 6, "GND", None, "gnd"),
    (7, "GPIO4", 4, "gpio", 8, "GPIO14", 14, "gpio"),
    (9, "GND", None, "gnd", 10, "GPIO15", 15, "gpio"),
    (11, "GPIO17", 17, "gpio", 12, "GPIO18", 18, "gpio"),
    (13, "GPIO27", 27, "gpio", 14, "GND", None, "gnd"),
    (15, "GPIO22", 22, "gpio", 16, "GPIO23", 23, "gpio"),
    (17, "3V3", None, "power", 18, "GPIO24", 24, "gpio"),
    (19, "GPIO10", 10, "gpio", 20, "GND", None, "gnd"),
    (21, "GPIO9", 9, "gpio", 22, "GPIO25", 25, "gpio"),
    (23, "GPIO11", 11, "gpio", 24, "GPIO8", 8, "gpio"),
    (25, "GND", None, "gnd", 26, "GPIO7", 7, "gpio"),
    (27, "ID_SD/GPIO0", 0, "gpio", 28, "ID_SC/GPIO1", 1, "gpio"),
    (29, "GPIO5", 5, "gpio", 30, "GND", None, "gnd"),
    (31, "GPIO6", 6, "gpio", 32, "GPIO12", 12, "gpio"),
    (33, "GPIO13", 13, "gpio", 34, "GND", None, "gnd"),
    (35, "GPIO19", 19, "gpio", 36, "GPIO16", 16, "gpio"),
    (37, "GPIO26", 26, "gpio", 38, "GPIO20", 20, "gpio"),
    (39, "GND", None, "gnd", 40, "GPIO21", 21, "gpio"),
]

GPIO_PINS = [
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19,
    20, 21, 22, 23, 24, 25, 26, 27,
]


def initialize_configured_pins():
    watch_pins = CONFIG.get("watch_pins", {})
    for pin_str, cfg in watch_pins.items():
        pin = int(pin_str)
        direction = str(cfg.get("dir", "IN")).upper()
        if direction == "IN":
            setup_input(pin, pull=cfg.get("pull", "up"))
        elif direction == "OUT":
            setup_output(pin, initial=cfg.get("initial", 0))


@app.on_event("startup")
async def startup_event():
    initialize_configured_pins()


@app.get("/")
async def get_index(request: Request):
    return TEMPLATES.TemplateResponse(
        "index.html",
        {
            "request": request,
            "header_rows": PHYSICAL_HEADER_ROWS,
        },
    )


@app.get("/api/pins")
async def get_pins_status():
    return JSONResponse(_build_state())


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_text(json.dumps({"type": "state", "pins": _build_state()}))
            try:
                message = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

            try:
                data = json.loads(message)
                action = data.get("action")
                pin = int(data.get("pin"))

                if pin not in GPIO_PINS:
                    raise ValueError(f"GPIO{pin} is not supported by this UI.")

                if action == "set_input":
                    setup_input(pin, pull=data.get("pull", "up"))
                elif action == "set_output":
                    setup_output(pin, initial=data.get("initial", 0))
                elif action == "write":
                    write_gpio(pin, data.get("value", 0))
                elif action == "toggle":
                    toggle_gpio(pin)
                else:
                    raise ValueError(f"Unknown action: {action}")

                await websocket.send_text(json.dumps({"type": "ack", "pin": pin}))
            except Exception as e:
                await websocket.send_text(
                    json.dumps(
                        {
                            "type": "error",
                            "pin": data.get("pin") if "data" in locals() else None,
                            "message": str(e),
                        }
                    )
                )

    except WebSocketDisconnect:
        print("[WS] Client disconnected")


def _build_state():
    state = {}
    for pin in GPIO_PINS:
        snapshot = get_pin_snapshot(pin)
        if snapshot.get("configured"):
            try:
                snapshot["value"] = read_gpio(pin)
            except Exception as e:
                snapshot["value"] = f"ERR: {e}"
        state[str(pin)] = snapshot
    return state