"""Tests for the panel-count configuration forms."""

import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
