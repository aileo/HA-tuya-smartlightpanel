"""Serialize local commands without blocking the Home Assistant event loop."""

import asyncio
import logging

import tinytuya

from .const import CONF_DEVICE_ID, CONF_LOCAL_KEY, CONF_PROTOCOL_VERSION
from .protocol import send_panel_command, send_panel_off_command


_PRIVATE_LOGGER = logging.Logger(__name__ + ".tinytuya")
_PRIVATE_LOGGER.disabled = True


class PanelDevice(tinytuya.OutletDevice):
    """Prevent TinyTuya debug messages from exposing local credentials."""

    def _device_logger(self, logger):
        return _PRIVATE_LOGGER


def create_device(data):
    """Create a nonpersistent TinyTuya client."""
    device = PanelDevice(
        data[CONF_DEVICE_ID], data["host"], data[CONF_LOCAL_KEY],
        connection_timeout=5, connection_retry_limit=1, connection_retry_delay=1,
    )
    device.set_version(float(data[CONF_PROTOCOL_VERSION]))
    return device


def validate_connection(data):
    """Verify that the device returns a valid status."""
    device = create_device(data)
    try:
        status = device.status()
        if not isinstance(status, dict) or not isinstance(status.get("dps"), dict):
            raise ConnectionError("Device did not return a valid status")
    finally:
        device.close()


class PanelCoordinator:
    """Own and serialize access to a single TinyTuya client."""

    def __init__(self, hass, data):
        self.hass = hass
        self.device = create_device(data)
        self._lock = asyncio.Lock()
        self._last_send = 0.0
        self._closed = False

    async def async_send(self, panel, hue, saturation, brightness):
        """Rate-limit and send one panel command."""
        async with self._lock:
            if self._closed:
                raise ConnectionError("Integration is unloaded")
            loop = asyncio.get_running_loop()
            await asyncio.sleep(max(0, 0.2 - (loop.time() - self._last_send)))
            job = asyncio.ensure_future(
                self.hass.async_add_executor_job(
                    send_panel_command, self.device, panel, hue, saturation, brightness
                )
            )
            try:
                await asyncio.shield(job)
            except asyncio.CancelledError:
                try:
                    await job
                except Exception:
                    pass
                raise
            finally:
                self._last_send = loop.time()

    async def async_send_off(self, panel):
        """Rate-limit and send one panel OFF command."""
        async with self._lock:
            if self._closed:
                raise ConnectionError("Integration is unloaded")
            loop = asyncio.get_running_loop()
            await asyncio.sleep(max(0, 0.2 - (loop.time() - self._last_send)))
            job = asyncio.ensure_future(
                self.hass.async_add_executor_job(
                    send_panel_off_command, self.device, panel
                )
            )
            try:
                await asyncio.shield(job)
            except asyncio.CancelledError:
                try:
                    await job
                except Exception:
                    pass
                raise
            finally:
                self._last_send = loop.time()

    async def async_close(self):
        """Close the client after any in-flight operation."""
        async with self._lock:
            self._closed = True
            await self.hass.async_add_executor_job(self.device.close)
