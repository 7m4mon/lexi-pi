# LeXI GPIO Controller for Raspberry Pi

LeXI-pi is a Raspberry Pi-based, LXI-like GPIO control and monitoring tool.  
It provides SCPI-style control over a raw TCP socket and a Web UI for visualizing and operating the Raspberry Pi 40-pin GPIO header.

At startup, the system initializes GPIOs from `config.json`, then starts the HTTP server, SCPI server, mDNS announcement, and basic network diagnostics.

## Features

- GPIO input and output configuration for Raspberry Pi
- SCPI-style command interface over raw TCP socket
- Web UI that visualizes the Raspberry Pi 40-pin header
- WebSocket-based live state updates
- mDNS service announcement
- Basic Ethernet link and duplicate IP diagnostics
- Optional alert LED indication when a network issue is detected

## Project Structure

```text
.
├─ main.py
├─ config.json
├─ config_loader.py
├─ gpio_driver.py
├─ scpi_server.py
├─ network_diagnostics.py
├─ web_interface.py
├─ templates/
│  └─ index.html
└─ static/
   └─ favicon.ico
```

### File Overview

- `main.py`  
  Entry point. Initializes GPIOs, runs network diagnostics, starts mDNS, launches the SCPI server, and starts the Web UI.

- `config_loader.py`  
  Loads and normalizes `config.json`, including hostname validation and GPIO configuration normalization.

- `gpio_driver.py`  
  Handles GPIO input/output using `gpiozero` and `pigpio`.

- `scpi_server.py`  
  Provides a SCPI-style TCP server on port 5025 by default.

- `network_diagnostics.py`  
  Checks Ethernet link state and duplicate IP conditions using `ethtool` and `arping`.

- `web_interface.py`  
  Provides the FastAPI + WebSocket Web UI.

- `templates/index.html`  
  Front-end page for GPIO header display and control.

## Requirements

- Raspberry Pi
- Python 3.11 or later recommended
- Linux environment
- `pigpio` daemon available
- Ethernet interface for network diagnostics

## Main Python Dependencies

This project mainly uses:

- `fastapi`
- `uvicorn`
- `jinja2`
- `gpiozero`
- `pigpio`

## Installation Example

Create a virtual environment if needed:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn jinja2 gpiozero pigpio
```

Start the `pigpio` daemon:

```bash
sudo pigpiod
```

If you want to use the network diagnostic features, install these tools as well:

```bash
sudo apt update
sudo apt install -y iputils-arping ethtool
```

## Configuration

The system is configured through `config.json`.

You can define:

- HTTP port
- SCPI port
- LED GPIO pin
- Ethernet interface name
- model / firmware / serial information
- GPIO startup configuration in `watch_pins`

Only the GPIOs listed in `watch_pins` are initialized automatically at startup.

### Example `config.json`

```json
{
  "hostname": "lexi-001",
  "http_port": 8080,
  "scpi_port": 5025,
  "led_pin": 21,
  "interface": "eth0",
  "model": "LeXI-01",
  "fw_version": "1.0.0",
  "serial": "SN001",
  "lxi_class": "LXI Class C v1.6",
  "watch_pins": {
    "4":  { "dir": "OUT", "initial": 0 },
    "5":  { "dir": "OUT", "initial": 0 },
    "6":  { "dir": "OUT", "initial": 0 },
    "12": { "dir": "OUT", "initial": 0 },
    "13": { "dir": "OUT", "initial": 0 },
    "16": { "dir": "OUT", "initial": 0 },
    "17": { "dir": "OUT", "initial": 0 },
    "18": { "dir": "OUT", "initial": 0 },
    "19": { "dir": "OUT", "initial": 0 },
    "20": { "dir": "OUT", "initial": 0 },
    "22": { "dir": "OUT", "initial": 0 },
    "23": { "dir": "OUT", "initial": 0 },
    "24": { "dir": "OUT", "initial": 0 },
    "25": { "dir": "OUT", "initial": 0 },
    "26": { "dir": "OUT", "initial": 0 },
    "27": { "dir": "OUT", "initial": 0 }
  }
}
```

### Notes on `watch_pins`

- Input pins use:
  - `"dir": "IN"`
  - optional `"pull": "up"` or `"pull": "down"`

- Output pins use:
  - `"dir": "OUT"`
  - optional `"initial": 0` or `1`

## Running the System

```bash
python3 main.py
```

At startup, the system performs the following steps:

1. Initializes GPIOs from `watch_pins`
2. Runs network diagnostics
3. Registers mDNS services
4. Starts the SCPI server
5. Starts the Web UI

## Web UI

Open the following URL in your browser:

```text
http://<RaspberryPi-IP-address>:8080/
```

The Web UI displays the Raspberry Pi 40-pin header in physical order and allows the following actions on GPIO pins:

- `IN↑` : configure as input with pull-up
- `IN↓` : configure as input with pull-down
- `OUT0` : configure as output and drive Low
- `OUT1` : configure as output and drive High
- `TOGGLE` : toggle an already configured output pin

### Important Notes

- GPIO2 and GPIO3 have fixed physical pull-up resistors, so `IN↓` is disabled for those pins.
- Power and GND pins are shown for reference only and are not controllable.

## favicon

If you use a favicon, place it here:

```text
static/favicon.ico
```

And include this in the `<head>` section of `templates/index.html`:

```html
<link rel="icon" href="/static/favicon.ico" type="image/x-icon">
```

## SCPI Server

The SCPI-style server listens on TCP port `5025` by default.

### Example Connection

```bash
nc <RaspberryPi-IP-address> 5025
```

## Supported SCPI Commands

### Identification

```text
*IDN?
```

Example response:

```text
nomulabo,LeXI-01,SN001,1.0.0
```

### Read GPIO

```text
MEAS:GPIO? 17
```

or

```text
MEASure:GPIO? 17
```

### Configure GPIO

```text
CONF:GPIO 17,IN,up
CONF:GPIO 18,OUT
```

### Write GPIO Output

```text
SOUR:GPIO 18,1
SOURce:GPIO 18,0
```

### Get GPIO Status

```text
STAT:GPIO? 18
STATus:GPIO? 17
```

Example responses:

```text
DIR:OUT,VAL:1
DIR:IN,PULL:UP,VAL:0
```

### Network Status

```text
STAT:NET?
```

Example response:

```text
IP:192.168.1.10,DUPLICATE:NO,LINK:UP
```

### Ping

```text
PING:HOST 192.168.1.1
PING:RES?
```

## GPIO Implementation Notes

`gpio_driver.py` provides the following main functions:

- `setup_input(pin, pull="up")`
- `setup_output(pin, initial_value=0, initial=None)`
- `read_gpio(pin)`
- `write_gpio(pin, value)`
- `toggle_gpio(pin)`
- `get_status(pin)`
- `get_pin_snapshot(pin)`
- `initialize_pins(watch_pins)`

### Notes

- GPIO numbering uses BCM numbering.
- GPIO2 and GPIO3 have fixed physical pull-ups; pull-down is not allowed.
- Writing to an uninitialized pin raises an error.

## Network Diagnostics

`network_diagnostics.py` performs:

- local IP detection
- duplicate IP detection using `arping`
- Ethernet link state check using `ethtool`
- alert LED control if a problem is detected

If either duplicate IP or link-down is detected, the configured LED pin is driven High.

## Recommended GPIO Policy

For safety, it is better to define only the GPIOs you actually want to initialize at startup.

Be careful not to conflict with reserved or commonly used pins such as:

- GPIO2 / GPIO3 for I2C
- GPIO7–11 for SPI
- GPIO14 / GPIO15 for UART
- GPIO21 if used as an alert LED


## License

MIT
