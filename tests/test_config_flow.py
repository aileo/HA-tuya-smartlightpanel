"""Tests for the panel-count configuration forms."""

import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

import voluptuous as vol

ROOT = Path(__file__).parents[1] / "custom_components/tuya_panel_lights"
PACKAGE = "config_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


class Flow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    def async_show_form(self, **kwargs):
        return kwargs

    def async_create_entry(self, **kwargs):
        return kwargs


modules = {
    name: types.ModuleType(name)
    for name in (
        "homeassistant", "homeassistant.const", "homeassistant.config_entries",
        "homeassistant.helpers", "homeassistant.helpers.selector",
    )
}
modules["homeassistant.const"].CONF_HOST = "host"
modules["homeassistant.config_entries"].ConfigFlow = Flow
modules["homeassistant.config_entries"].OptionsFlow = Flow
selector = modules["homeassistant.helpers.selector"]
selector.TextSelector = lambda config: str
selector.TextSelectorConfig = lambda **kwargs: kwargs
selector.TextSelectorType = types.SimpleNamespace(PASSWORD="password")
modules["homeassistant"].config_entries = modules["homeassistant.config_entries"]
modules["homeassistant.helpers"].selector = selector
coordinator = types.ModuleType(f"{PACKAGE}.coordinator")
coordinator.validate_connection = lambda data: None
modules[coordinator.__name__] = coordinator
with patch.dict(sys.modules, modules):
    spec = importlib.util.spec_from_file_location(
        f"{PACKAGE}.config_flow", ROOT / "config_flow.py"
    )
    config_flow = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config_flow)


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    def reconfigure_flow(self):
        flow = config_flow.TuyaPanelLightsConfigFlow()
        entry = types.SimpleNamespace(data={
            "device_id": "original-device",
            "host": "127.0.0.1",
            "local_key": "x" * 16,
            "protocol_version": "3.5",
            "panel_count": 12,
        })
        flow.context = {"entry_id": "entry"}
        flow.hass = types.SimpleNamespace(
            config_entries=types.SimpleNamespace(
                async_get_entry=Mock(return_value=entry)
            ),
            async_add_executor_job=AsyncMock(),
        )
        flow.async_update_reload_and_abort = Mock(return_value={"type": "abort"})
        return flow, entry

    async def test_setup_schema_panel_count_boundaries(self):
        flow = config_flow.TuyaPanelLightsConfigFlow()
        form = await flow.async_step_user()
        schema = form["data_schema"]
        data = {
            "device_id": "id",
            "host": "127.0.0.1",
            "local_key": "x" * 16,
        }
        self.assertEqual(schema(data)["panel_count"], 6)
        for count in (1, 12):
            self.assertEqual(schema({**data, "panel_count": count})["panel_count"], count)
        for count in (0, 13, 1.5):
            with self.subTest(count=count), self.assertRaises(vol.Invalid):
                schema({**data, "panel_count": count})

    async def test_options_defaults_and_changes(self):
        entry = types.SimpleNamespace(data={}, options={})
        flow = config_flow.TuyaPanelLightsOptionsFlow(entry)
        form = await flow.async_step_init()
        self.assertEqual(form["data_schema"]({})["panel_count"], 6)
        for count in (0, 13, 1.5):
            with self.subTest(count=count), self.assertRaises(vol.Invalid):
                form["data_schema"]({"panel_count": count})
        result = await flow.async_step_init({"panel_count": 12})
        self.assertEqual(result["data"], {"panel_count": 12})
        entry.data = {"panel_count": 4}
        self.assertEqual((await flow.async_step_init())["data_schema"]({})["panel_count"], 4)
        entry.options = {"panel_count": 9}
        self.assertEqual((await flow.async_step_init())["data_schema"]({})["panel_count"], 9)

    async def test_reconfigure_preserves_identity_and_omitted_or_blank_key(self):
        for key in (None, "", "y" * 16):
            with self.subTest(key_present=bool(key)):
                flow, entry = self.reconfigure_flow()
                data = {"host": " 127.0.0.2 ", "protocol_version": "3.4"}
                if key is not None:
                    data["local_key"] = key
                await flow.async_step_reconfigure(data)
                candidate = flow.async_update_reload_and_abort.call_args.kwargs["data"]
                self.assertEqual(candidate, {
                    **entry.data,
                    "host": "127.0.0.2",
                    "local_key": key or entry.data["local_key"],
                    "protocol_version": "3.4",
                })
                self.assertEqual(entry.data["host"], "127.0.0.1")
                flow.hass.async_add_executor_job.assert_awaited_once()

    async def test_reconfigure_rejects_bad_input_and_failed_connection(self):
        for invalid in (
            {"host": "not-an-address"},
            {"local_key": "short"},
            {"local_key": "\u20ac" * 16},
        ):
            flow, entry = self.reconfigure_flow()
            result = await flow.async_step_reconfigure({
                "host": "127.0.0.2", "protocol_version": "3.5", **invalid
            })
            self.assertEqual(result["errors"], {"base": "invalid_input"})
            flow.async_update_reload_and_abort.assert_not_called()
        flow, entry = self.reconfigure_flow()
        flow.hass.async_add_executor_job.side_effect = ConnectionError()
        result = await flow.async_step_reconfigure({
            "host": "127.0.0.2", "protocol_version": "3.5"
        })
        self.assertEqual(result["errors"], {"base": "cannot_connect"})
        self.assertEqual(entry.data["host"], "127.0.0.1")
        flow.async_update_reload_and_abort.assert_not_called()


if __name__ == "__main__":
    unittest.main()
