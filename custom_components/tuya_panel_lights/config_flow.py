"""Configuration flow for Tuya Panel Lights."""

import ipaddress

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.helpers import selector

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_PANEL_COUNT,
    CONF_PROTOCOL_VERSION,
    DEFAULT_PANEL_COUNT,
    DEFAULT_PROTOCOL_VERSION,
    DOMAIN,
    MAX_PANEL_COUNT,
)
from .coordinator import validate_connection


class TuyaPanelLightsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a local panel device."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(config_entry):
        """Allow the panel count to be changed after setup."""
        return TuyaPanelLightsOptionsFlow(config_entry)

    async def async_step_user(self, user_input=None):
        """Collect credentials and validate the connection."""
        errors = {}
        if user_input is not None:
            user_input[CONF_DEVICE_ID] = user_input[CONF_DEVICE_ID].strip()
            user_input[CONF_HOST] = user_input[CONF_HOST].strip()
            try:
                address = ipaddress.ip_address(user_input[CONF_HOST])
                if address.version != 4:
                    raise ValueError
                if not user_input[CONF_DEVICE_ID] or len(
                    user_input[CONF_LOCAL_KEY].encode("latin-1")
                ) != 16:
                    raise ValueError
            except ValueError:
                errors["base"] = "invalid_input"
            else:
                await self.async_set_unique_id(user_input[CONF_DEVICE_ID])
                self._abort_if_unique_id_configured()
                try:
                    await self.hass.async_add_executor_job(validate_connection, user_input)
                except Exception:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title="Tuya Panel Lights", data=user_input
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_LOCAL_KEY): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_PROTOCOL_VERSION, default=DEFAULT_PROTOCOL_VERSION
                ): vol.In(["3.3", "3.4", "3.5"]),
                vol.Required(
                    CONF_PANEL_COUNT, default=DEFAULT_PANEL_COUNT
                ): vol.All(int, vol.Range(min=1, max=MAX_PANEL_COUNT)),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class TuyaPanelLightsOptionsFlow(config_entries.OptionsFlow):
    """Configure the number of panels."""

    def __init__(self, config_entry):
        self._entry = config_entry

    async def async_step_init(self, user_input=None):
        """Set the number of panel entities."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        count = self._entry.options.get(
            CONF_PANEL_COUNT, self._entry.data.get(CONF_PANEL_COUNT, DEFAULT_PANEL_COUNT)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PANEL_COUNT, default=count): vol.All(
                        int, vol.Range(min=1, max=MAX_PANEL_COUNT)
                    )
                }
            ),
        )
