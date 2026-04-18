#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
main.py

Entry point for LeXI system:
- Initializes GPIO from config
- Launches SCPI server
- Starts Web UI (FastAPI + WebSocket)
- Registers mDNS services
- Checks LAN status and sets alert LED if needed

Author: 野村 (nomulabo)
"""

import asyncio
import threading

import uvicorn

from config_loader import load_config
from gpio_driver import initialize_pins
from mdns_announcer import MDNSAnnouncer
from network_diagnostics import check_and_set_led
from scpi_server import run_server as run_scpi
from web_interface import app as web_app

config = load_config()
HTTP_PORT = int(config.get("http_port", 8080))
SCPI_PORT = int(config.get("scpi_port", 5025))
HOST = "0.0.0.0"
WATCH_PINS = config.get("watch_pins", {})


def start_scpi_server():
    run_scpi(port=SCPI_PORT)


def start_mdns():
    announcer = MDNSAnnouncer(
        hostname=config.get("hostname", "lexi-001"),
        scpi_port=SCPI_PORT,
        http_port=HTTP_PORT,
    )
    announcer.register_services()
    return announcer


async def start_web_interface():
    config_uvicorn = uvicorn.Config(web_app, host=HOST, port=HTTP_PORT, log_level="info")
    server = uvicorn.Server(config_uvicorn)
    await server.serve()


def main():
    print("[MAIN] Starting LeXI...")

    initialize_pins(WATCH_PINS)
    check_and_set_led()
    announcer = start_mdns()

    scpi_thread = threading.Thread(target=start_scpi_server, daemon=True)
    scpi_thread.start()

    try:
        asyncio.run(start_web_interface())
    except KeyboardInterrupt:
        print("[MAIN] Keyboard interrupt received.")
    finally:
        announcer.unregister_services()
        print("[MAIN] LeXI shutting down.")


if __name__ == "__main__":
    main()
