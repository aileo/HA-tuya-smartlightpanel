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


def _validate_input(data):
    """Validate and normalize local connection details without logging them."""
    data[CONF_DEVICE_ID] = data[CONF_DEVICE_ID].strip()
    data[CONF_HOST] = data[CONF_HOST].strip()
    if ipaddress.ip_address(data[CONF_HOST]).version != 4:
        raise ValueError("An IPv4 address is required")
    if not data[CONF_DEVICE_ID] or len(data[CONF_LOCAL_KEY].encode("latin-1")) != 16:
        raise ValueError("Invalid local credentials")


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
            user_input = dict(user_input)
            try:
                _validate_input(user_input)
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

    async def async_step_reconfigure(self, user_input=None):
        """Update connection details without replacing the device or entities."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="unknown_entry")

        errors = {}
        if user_input is not None:
            candidate = {
                **entry.data,
                CONF_HOST: user_input[CONF_HOST],
                CONF_LOCAL_KEY: user_input.get(CONF_LOCAL_KEY)
                or entry.data[CONF_LOCAL_KEY],
                CONF_PROTOCOL_VERSION: user_input[CONF_PROTOCOL_VERSION],
            }
            try:
                _validate_input(candidate)
            except ValueError:
                errors["base"] = "invalid_input"
            else:
                try:
                    await self.hass.async_add_executor_job(validate_connection, candidate)
                except (ConnectionError, OSError, ValueError):
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_update_reload_and_abort(
                        entry, data=candidate, reason="reconfigure_successful"
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=entry.data[CONF_HOST]): str,
                vol.Optional(CONF_LOCAL_KEY): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_PROTOCOL_VERSION,
                    default=entry.data[CONF_PROTOCOL_VERSION],
                ): vol.In(["3.3", "3.4", "3.5"]),
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema, errors=errors
        )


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
