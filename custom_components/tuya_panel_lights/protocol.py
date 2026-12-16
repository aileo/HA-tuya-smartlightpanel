"""Encode and send the documented panel command."""

import base64
import math
import struct

from .const import MAX_PANEL_COUNT


class PanelCommandError(Exception):
    """A panel command could not be sent."""


def _number(value, minimum, maximum, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def _validate_panel(panel):
    if (
        isinstance(panel, bool)
        or not isinstance(panel, int)
        or not 1 <= panel <= MAX_PANEL_COUNT
    ):
        raise ValueError(f"panel must be an integer between 1 and {MAX_PANEL_COUNT}")


def encode_panel_command(panel, hue, saturation, brightness):
    """Encode HA hue, saturation percentage, and brightness (0–255)."""
    _validate_panel(panel)
    hue = _number(hue, 0, 360, "hue")
    saturation = _number(saturation, 0, 100, "saturation")
    brightness = _number(brightness, 0, 255, "brightness")
    payload = struct.pack(
        ">5BHHH2B",
        0,
        1,
        0,
        12,
        1,
        round(hue),
        round(saturation * 10),
        round(brightness * 1000 / 255),
        0x81,
        panel,
    )
    return base64.b64encode(payload).decode("ascii")


def encode_panel_off_command(panel):
    """Encode the RAW command to switch off one panel."""
    _validate_panel(panel)
    payload = struct.pack(">5BHHH2B", 0, 1, 0, 12, 2, 0, 0, 0, 0x81, panel)
    return base64.b64encode(payload).decode("ascii")


def _send_command(device, payload):
    try:
        result = device.set_value(61, payload, nowait=True)
    except Exception as err:
        raise PanelCommandError("Unable to send panel command") from err
    if result is not None:
        raise PanelCommandError("Device returned an unexpected command response")


def send_panel_command(device, panel, hue, saturation, brightness):
    """Send a panel command; an empty nowait response is expected."""
    payload = encode_panel_command(panel, hue, saturation, brightness)
    _send_command(device, payload)


def send_panel_off_command(device, panel):
    """Send an individual panel OFF command; an empty response is expected."""
    payload = encode_panel_off_command(panel)
    _send_command(device, payload)
