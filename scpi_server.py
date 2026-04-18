#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
scpi_server.py

SCPI-over-RAW-Socket server for the LeXI project.
Optimized for simple VISA/NI MAX use as a TCPIP SOCKET instrument.

Supported SCPI Commands:
  *IDN?
  MEASure:GPIO? <pin>   / MEAS:GPIO? <pin>
  CONF:GPIO <pin>,<direction>[,<pull>]
  SOURce:GPIO <pin>,<value> / SOUR:GPIO <pin>,<value>
  STATus:GPIO? <pin>    / STAT:GPIO? <pin>
  STATus:NET?           / STAT:NET?
  PING:HOST <ip>
  PING:RESult?          / PING:RES?

Author: 野村 (nomulabo)
"""

import re
import socket
import socketserver
import subprocess

from config_loader import load_config
from gpio_driver import get_status, read_gpio, setup_input, setup_output, write_gpio
from network_diagnostics import check_duplicate_ip, check_link_down, get_own_ip

CONFIG = load_config()
HOST = "0.0.0.0"
PORT = int(CONFIG.get("scpi_port", 5025))
TIMEOUT_SEC = 300
last_ping_result = None


def idn_string():
    return ",".join([
        "nomulabo",
        str(CONFIG.get("model", "LeXI-01")),
        str(CONFIG.get("serial", "SN001")),
        str(CONFIG.get("fw_version", "1.0.0")),
    ])


def run_ping(ip: str, count=3):
    global last_ping_result
    try:
        result = subprocess.run(
            ["ping", "-c", str(count), ip],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5,
        )
        output = result.stdout.decode(errors="ignore")
        success = result.returncode == 0
        summary = output.strip().split("\n")[-2:]
        last_ping_result = "\n".join(summary) if success else "PING FAILED"
        return "OK" if success else "FAIL"
    except Exception as e:
        last_ping_result = f"ERROR: {e}"
        return "ERROR"


class ThreadingSCPIserver(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


class SCPIHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(TIMEOUT_SEC)
        while True:
            try:
                raw = self.rfile.readline()
                if raw == b"":
                    break

                data = raw.decode("utf-8", errors="ignore").strip()
                if not data:
                    continue

                print(f"[SCPI] Received: {data}")
                response = self.handle_command(data)
                self.wfile.write((response + "\r\n").encode("utf-8"))
            except socket.timeout:
                print("[SCPI] Client idle timeout")
                break
            except Exception as e:
                print(f"[SCPI] Error: {e}")
                break

    def handle_command(self, cmd):
        cmd = cmd.strip()

        if cmd.upper() == "*IDN?":
            return idn_string()

        match = re.match(r"MEAS(?:URE)?:GPIO\?\s*(\d+)", cmd, re.IGNORECASE)
        if match:
            pin = int(match.group(1))
            try:
                return str(read_gpio(pin))
            except Exception as e:
                return f"ERROR: {e}"

        match = re.match(r"CONF:GPIO\s+(\d+),\s*(IN|OUT)(?:,\s*(\w+))?", cmd, re.IGNORECASE)
        if match:
            pin = int(match.group(1))
            direction = match.group(2).upper()
            pull = match.group(3)
            try:
                if direction == "IN":
                    setup_input(pin, pull=(pull or "up"))
                else:
                    setup_output(pin)
                return "OK"
            except Exception as e:
                return f"ERROR: {e}"

        match = re.match(r"SOUR(?:CE)?:GPIO\s+(\d+),\s*([01])", cmd, re.IGNORECASE)
        if match:
            pin = int(match.group(1))
            value = int(match.group(2))
            try:
                write_gpio(pin, value)
                return "OK"
            except Exception as e:
                return f"ERROR: {e}"

        match = re.match(r"STAT(?:US)?:GPIO\?\s*(\d+)", cmd, re.IGNORECASE)
        if match:
            pin = int(match.group(1))
            try:
                return get_status(pin)
            except Exception as e:
                return f"ERROR: {e}"

        if re.match(r"STAT(?:US)?:NET\?", cmd, re.IGNORECASE):
            try:
                ip = get_own_ip()
                is_dup = check_duplicate_ip(ip)
                link_down = check_link_down()
                duplicate = "YES" if is_dup else "NO"
                link = "DOWN" if link_down else "UP"
                return f"IP:{ip},DUPLICATE:{duplicate},LINK:{link}"
            except Exception as e:
                return f"IP:UNKNOWN,DUPLICATE:ERROR ({e})"

        match = re.match(r"PING:HOST\s+([\d\.]+)", cmd, re.IGNORECASE)
        if match:
            ip = match.group(1)
            return run_ping(ip)

        if re.match(r"PING:RES(?:ULT)?\?", cmd, re.IGNORECASE):
            return last_ping_result if last_ping_result else "NO PING YET"

        return "ERROR: Unknown command"


def run_server(host=HOST, port=PORT):
    with ThreadingSCPIserver((host, port), SCPIHandler) as server:
        print(f"[SCPI] Listening on {host}:{port}...")
        server.serve_forever()


if __name__ == "__main__":
    run_server()
