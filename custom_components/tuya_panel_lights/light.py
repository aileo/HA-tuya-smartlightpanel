"""Optimistic, per-panel lights."""

import asyncio

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_DEVICE_ID, DOMAIN, PANEL_COUNT
from .protocol import PanelCommandError


async def async_setup_entry(hass, entry, async_add_entities):
    """Add one light for each supported panel."""
    async_add_entities(
        PanelLight(entry.runtime_data, entry.data[CONF_DEVICE_ID], panel)
        for panel in range(1, PANEL_COUNT + 1)
    )


class PanelLight(RestoreEntity, LightEntity):
    """Represent the last successfully commanded state of one panel."""

    _attr_has_entity_name = True
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS
    _attr_should_poll = False

    def __init__(self, coordinator, device_id, panel):
        self.coordinator = coordinator
        self.panel = panel
        self._attr_unique_id = f"{device_id}_panel_{panel}"
        self._attr_name = f"Panel {panel}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)}, name="Tuya Panel Lights"
        )
        self._attr_is_on = None
        self._attr_hs_color = None
        self._attr_brightness = None
        self._command_lock = asyncio.Lock()

    @property
    def extra_state_attributes(self):
        """Keep the last commanded colour available for restore while off."""
        attributes = dict(super().extra_state_attributes or {})
        if self._attr_hs_color is not None:
            attributes[ATTR_HS_COLOR] = self._attr_hs_color
        if self._attr_brightness is not None:
            attributes[ATTR_BRIGHTNESS] = self._attr_brightness
        return attributes

    async def async_added_to_hass(self):
        """Restore commanded values, not a physical device reading."""
        await super().async_added_to_hass()
        state = await self.async_get_last_state()
        if state is not None:
            if state.state in (STATE_ON, STATE_OFF):
                self._attr_is_on = state.state == STATE_ON
            hs_color = state.attributes.get(ATTR_HS_COLOR)
            if hs_color is not None:
                self._attr_hs_color = tuple(hs_color)
            brightness = state.attributes.get(ATTR_BRIGHTNESS)
            if brightness is not None:
                self._attr_brightness = brightness

    async def async_turn_on(self, **kwargs):
        """Send a colour command for this panel only."""
        async with self._command_lock:
            hs = kwargs.get(ATTR_HS_COLOR) or self._attr_hs_color or (0, 100)
            brightness = kwargs.get(ATTR_BRIGHTNESS, self._attr_brightness)
            if brightness is None:
                brightness = 255
            try:
                await self.coordinator.async_send(self.panel, *hs, brightness)
            except (PanelCommandError, ConnectionError, ValueError):
                raise HomeAssistantError("Could not send panel command") from None
            self._attr_hs_color = tuple(hs)
            self._attr_brightness = brightness
            self._attr_is_on = True
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        """Send an individual OFF command without changing saved colour."""
        async with self._command_lock:
            try:
                await self.coordinator.async_send_off(self.panel)
            except (PanelCommandError, ConnectionError, ValueError):
                raise HomeAssistantError("Could not send panel command") from None
            self._attr_is_on = False
            self.async_write_ha_state()
