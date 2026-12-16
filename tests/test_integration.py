"""Tests for state and connection behavior without Home Assistant or hardware."""

import asyncio
import importlib.util
import logging
from pathlib import Path
import sys
import threading
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).parents[1] / "custom_components/tuya_panel_lights"
PACKAGE = "panel_test"


def load(name):
    spec = importlib.util.spec_from_file_location(f"{PACKAGE}.{name}", ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
const = load("const")
protocol = load("protocol")


class RestoreEntity:
    async def async_added_to_hass(self):
        pass

    async def async_get_last_state(self):
        return getattr(self, "last_state", None)

    def async_write_ha_state(self):
        pass


class LightEntity:
    @property
    def extra_state_attributes(self):
        return {}


class HomeAssistantError(Exception):
    pass


fake_modules = {
    name: types.ModuleType(name)
    for name in (
        "homeassistant", "homeassistant.components",
        "homeassistant.components.light", "homeassistant.const",
        "homeassistant.exceptions", "homeassistant.helpers",
        "homeassistant.helpers.device_registry", "homeassistant.helpers.entity_registry",
        "homeassistant.helpers.restore_state",
    )
}
light_module = fake_modules["homeassistant.components.light"]
light_module.ATTR_BRIGHTNESS = "brightness"
light_module.ATTR_HS_COLOR = "hs_color"
light_module.ColorMode = types.SimpleNamespace(HS="hs")
light_module.LightEntity = LightEntity
fake_modules["homeassistant.const"].STATE_ON = "on"
fake_modules["homeassistant.const"].STATE_OFF = "off"
fake_modules["homeassistant.const"].Platform = types.SimpleNamespace(LIGHT="light")
fake_modules["homeassistant.exceptions"].HomeAssistantError = HomeAssistantError
fake_modules["homeassistant.helpers.device_registry"].DeviceInfo = dict
fake_modules["homeassistant.helpers.restore_state"].RestoreEntity = RestoreEntity
with patch.dict(sys.modules, fake_modules):
    light = load("light")
coordinator = load("coordinator")
with patch.dict(sys.modules, fake_modules):
    spec = importlib.util.spec_from_file_location(f"{PACKAGE}.bootstrap", ROOT / "__init__.py")
    bootstrap = importlib.util.module_from_spec(spec)
    bootstrap.__package__ = PACKAGE
    spec.loader.exec_module(bootstrap)


class LightTests(unittest.IsolatedAsyncioTestCase):
    async def test_configured_counts_and_registry_cleanup(self):
        registry = Mock()
        registry.async_get_entity_id.side_effect = (
            lambda domain, platform, unique: unique
        )
        registry.async_get.side_effect = lambda entity_id: types.SimpleNamespace(
            config_entry_id="other" if entity_id.endswith("_8") else "entry"
        )
        entry = types.SimpleNamespace(
            entry_id="entry",
            data={const.CONF_DEVICE_ID: "test-device"},
            options={},
            runtime_data=object(),
        )
        added = []
        with patch.object(light.er, "async_get", return_value=registry, create=True):
            await light.async_setup_entry(None, entry, lambda entities: added.extend(entities))
            self.assertEqual([panel.panel for panel in added], list(range(1, 7)))
            removed = {call.args[0] for call in registry.async_remove.call_args_list}
            self.assertEqual(
                removed, {f"test-device_panel_{i}" for i in range(7, 13) if i != 8}
            )
            registry.reset_mock()
            entry.options = {const.CONF_PANEL_COUNT: 12}
            added.clear()
            await light.async_setup_entry(None, entry, lambda entities: added.extend(entities))
            self.assertEqual([panel.panel for panel in added], list(range(1, 13)))
            registry.async_remove.assert_not_called()
            entry.options = {const.CONF_PANEL_COUNT: 1}
            added.clear()
            await light.async_setup_entry(None, entry, lambda entities: added.extend(entities))
            self.assertEqual([panel.panel for panel in added], [1])
            self.assertIn("test-device_panel_2", {
                call.args[0] for call in registry.async_remove.call_args_list
            })
            entry.data[const.CONF_PANEL_COUNT] = 4
            entry.options = {}
            added.clear()
            await light.async_setup_entry(None, entry, lambda entities: added.extend(entities))
            self.assertEqual([panel.panel for panel in added], list(range(1, 5)))

    async def test_options_listener_reloads_entry(self):
        hass = types.SimpleNamespace(config_entries=types.SimpleNamespace(
            async_forward_entry_setups=AsyncMock(), async_reload=AsyncMock()
        ))
        entry = Mock()
        entry.data = {}
        entry.entry_id = "entry"
        with patch.object(bootstrap, "PanelCoordinator"):
            self.assertTrue(await bootstrap.async_setup_entry(hass, entry))
        entry.add_update_listener.assert_called_once_with(bootstrap.async_reload_entry)
        entry.async_on_unload.assert_called_once_with(entry.add_update_listener.return_value)
        await bootstrap.async_reload_entry(hass, entry)
        hass.config_entries.async_reload.assert_awaited_once_with("entry")

    async def test_independent_states_and_failed_command(self):
        client = types.SimpleNamespace(async_send=AsyncMock())
        first = light.PanelLight(client, "test-device", 1)
        second = light.PanelLight(client, "test-device", 2)
        await first.async_turn_on(hs_color=(120, 50), brightness=100)
        await second.async_turn_on(hs_color=(240, 80), brightness=200)
        client.async_send.assert_any_await(1, 120, 50, 100)
        client.async_send.assert_any_await(2, 240, 80, 200)
        self.assertEqual(first._attr_hs_color, (120, 50))
        self.assertEqual(second._attr_brightness, 200)
        self.assertNotEqual(first._attr_unique_id, second._attr_unique_id)
        client.async_send.side_effect = protocol.PanelCommandError()
        with self.assertRaises(HomeAssistantError):
            await first.async_turn_on(brightness=10)
        self.assertEqual(first._attr_brightness, 100)
        with self.assertRaises(HomeAssistantError):
            client.async_send_off = AsyncMock(
                side_effect=protocol.PanelCommandError()
            )
            await second.async_turn_off()
        self.assertTrue(second._attr_is_on)
        self.assertEqual(second._attr_brightness, 200)

    async def test_off_and_on_restore_last_colour_and_brightness(self):
        client = types.SimpleNamespace(
            async_send=AsyncMock(), async_send_off=AsyncMock()
        )
        panel = light.PanelLight(client, "test-device", 3)
        await panel.async_turn_on(hs_color=(172, 100), brightness=128)
        await panel.async_turn_off()

        self.assertFalse(panel._attr_is_on)
        self.assertEqual(panel._attr_hs_color, (172, 100))
        self.assertEqual(panel._attr_brightness, 128)
        self.assertEqual(
            panel.extra_state_attributes,
            {"panel_index": 3, "hs_color": (172, 100), "brightness": 128},
        )
        client.async_send_off.assert_awaited_once_with(3)

        await panel.async_turn_on()
        client.async_send.assert_any_await(3, 172, 100, 128)
        self.assertTrue(panel._attr_is_on)

    async def test_restores_saved_colour_while_off_and_uses_defaults_when_missing(
        self,
    ):
        client = types.SimpleNamespace(
            async_send=AsyncMock(), async_send_off=AsyncMock()
        )
        restored = light.PanelLight(client, "test-device", 3)
        restored.last_state = types.SimpleNamespace(
            state="off", attributes={"hs_color": [210, 45], "brightness": 93}
        )
        await restored.async_added_to_hass()
        self.assertFalse(restored._attr_is_on)
        await restored.async_turn_on()
        client.async_send.assert_awaited_once_with(3, 210, 45, 93)

        fresh = light.PanelLight(client, "test-device", 4)
        await fresh.async_turn_on()
        client.async_send.assert_awaited_with(4, 0, 100, 255)

    async def test_six_panel_power_states_are_independent(self):
        client = types.SimpleNamespace(
            async_send=AsyncMock(), async_send_off=AsyncMock()
        )
        panels = [light.PanelLight(client, "test-device", i) for i in range(1, 7)]
        for panel in panels:
            await panel.async_turn_on(
                hs_color=(panel.panel * 30, 50), brightness=panel.panel * 20
            )
        await panels[2].async_turn_off()
        await panels[4].async_turn_off()

        self.assertEqual(
            [panel._attr_is_on for panel in panels],
            [True, True, False, True, False, True],
        )
        self.assertEqual(
            [panel._attr_hs_color for panel in panels],
            [(30, 50), (60, 50), (90, 50), (120, 50), (150, 50), (180, 50)],
        )
        self.assertEqual(
            [panel._attr_brightness for panel in panels], [20, 40, 60, 80, 100, 120]
        )
        self.assertEqual(
            [call.args for call in client.async_send_off.await_args_list],
            [(3,), (5,)],
        )

    async def test_restore_and_serialized_partial_updates(self):
        client = types.SimpleNamespace(async_send=AsyncMock())
        panel = light.PanelLight(client, "test-device", 1)
        panel.last_state = types.SimpleNamespace(
            state="on", attributes={"hs_color": [30, 40], "brightness": 70}
        )
        await panel.async_added_to_hass()
        await asyncio.gather(
            panel.async_turn_on(hs_color=(60, 80)),
            panel.async_turn_on(brightness=90),
        )
        client.async_send.assert_any_await(1, 60, 80, 70)
        client.async_send.assert_any_await(1, 60, 80, 90)


class ConnectionTests(unittest.IsolatedAsyncioTestCase):
    def test_device_debug_logging_is_disabled(self):
        device = coordinator.PanelDevice("test-device", "localhost", "x" * 16)
        try:
            self.assertFalse(device._log.isEnabledFor(logging.DEBUG))
        finally:
            device.close()

    def test_validation_closes_connection(self):
        device = Mock()
        device.status.return_value = {"dps": {}}
        with patch.object(coordinator, "create_device", return_value=device):
            coordinator.validate_connection({})
            device.status.return_value = {"Error": "offline"}
            with self.assertRaises(ConnectionError):
                coordinator.validate_connection({})
            device.status.side_effect = TimeoutError()
            with self.assertRaises(TimeoutError):
                coordinator.validate_connection({})
        self.assertEqual(device.close.call_count, 3)

    async def test_serialization_and_unload(self):
        device = Mock()
        device.set_value.return_value = None

        class Hass:
            async def async_add_executor_job(self, func, *args):
                return await asyncio.to_thread(func, *args)

        with patch.object(coordinator, "create_device", return_value=device):
            client = coordinator.PanelCoordinator(Hass(), {})
            await asyncio.gather(
                client.async_send(1, 0, 0, 255),
                client.async_send(2, 0, 0, 255),
            )
            await client.async_send_off(3)
            await client.async_close()
            with self.assertRaises(ConnectionError):
                await client.async_send(3, 0, 0, 255)
        self.assertEqual(device.set_value.call_count, 3)
        device.set_value.assert_any_call(
            61, protocol.encode_panel_off_command(3), nowait=True
        )
        device.close.assert_called_once()

    async def test_cancelled_send_finishes_before_close(self):
        started = threading.Event()
        release = threading.Event()
        device = Mock()

        def send(*args, **kwargs):
            started.set()
            release.wait(5)

        device.set_value.side_effect = send

        class Hass:
            async def async_add_executor_job(self, func, *args):
                return await asyncio.to_thread(func, *args)

        with patch.object(coordinator, "create_device", return_value=device):
            client = coordinator.PanelCoordinator(Hass(), {})
            sending = asyncio.create_task(client.async_send(1, 0, 0, 255))
            self.assertTrue(await asyncio.to_thread(started.wait, 5))
            sending.cancel()
            closing = asyncio.create_task(client.async_close())
            await asyncio.sleep(0.01)
            device.close.assert_not_called()
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await sending
            await closing
        device.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
