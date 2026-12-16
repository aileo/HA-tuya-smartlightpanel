"""Tuya Panel Lights integration."""

from homeassistant.const import Platform

from .coordinator import PanelCoordinator

PLATFORMS = [Platform.LIGHT]


async def async_setup_entry(hass, entry):
    """Set up a configured device."""
    entry.runtime_data = PanelCoordinator(hass, entry.data)
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        await entry.runtime_data.async_close()
        raise
    return True


async def async_unload_entry(hass, entry):
    """Unload entities and close the client."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_close()
    return True
