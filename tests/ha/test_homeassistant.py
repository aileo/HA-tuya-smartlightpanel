"""Exercise setup, lifecycle and the blueprint in HA, not fake HA classes."""

import asyncio
from datetime import timedelta
from importlib.util import find_spec
from pathlib import Path
import shutil
from unittest.mock import Mock, call

import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import STATE_OFF
from homeassistant.core import State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

if find_spec("pytest_homeassistant") is not None:
    from pytest_homeassistant.common import (
        MockConfigEntry,
        async_fire_time_changed,
        mock_restore_cache,
    )
else:
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        async_fire_time_changed,
        mock_restore_cache,
    )

from custom_components.tuya_panel_lights.protocol import PanelCommandError


DOMAIN = "tuya_panel_lights"
DATA = {
    "device_id": "test-device",
    "host": "127.0.0.1",
    "local_key": "x" * 16,
    "protocol_version": "3.5",
    "panel_count": 2,
}


async def setup_entry(hass, count=2):
    entry = MockConfigEntry(
        domain=DOMAIN, title="Tuya Panel Lights",
        unique_id="test-device", data={**DATA, "panel_count": count},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def panel_entity(hass, index):
    return er.async_get(hass).async_get_entity_id(
        "light", DOMAIN, f"test-device_panel_{index}"
    )


async def setup_timer(hass, flash_count=1, direction="ascending"):
    source = (
        Path(__file__).parents[2]
        / "blueprints/script/tuya_panel_lights/panel_timer.yaml"
    )
    target = Path(hass.config.path("blueprints/script/tuya_panel_lights/panel_timer.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    device_id = er.async_get(hass).async_get(panel_entity(hass, 1)).device_id
    assert await async_setup_component(hass, "script", {
        "script": {
            "panel_timer": {
                "use_blueprint": {
                    "path": "tuya_panel_lights/panel_timer.yaml",
                    "input": {
                        "target_device": device_id,
                        "default_duration": 1,
                        "flash_count": flash_count,
                        "flash_interval": 1,
                        "direction": direction,
                    },
                }
            }
        }
    })
    await hass.async_block_till_done()
    assert hass.states.get("script.panel_timer") is not None


async def tick(hass, freezer, seconds):
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass, dt_util.utcnow())
    await asyncio.sleep(0)


def watch_timer_delays(hass, entity_id="script.panel_timer"):
    script = hass.data["script"].get_entity(entity_id).script
    listener = script.change_listener
    delays = asyncio.Queue()

    @callback
    def changed():
        listener()
        if script.is_running and (script.last_action or "").startswith("delay "):
            delays.put_nowait(script.last_action)

    # Delayed repeat subscripts stay tracked; draining all HA tasks would wait
    # for the entire countdown instead of letting the test advance time.
    script.change_listener = changed
    return delays


def start_timer(hass):
    return hass.async_create_background_task(
        hass.services.async_call("script", "panel_timer", {}, blocking=True),
        "test panel timer",
    )


async def test_user_setup_connection_error_and_duplicate(hass, device_boundary):
    device, _, _ = device_boundary
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user"
    device.status.side_effect = ConnectionError()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], DATA)
    assert result["errors"] == {"base": "cannot_connect"}
    device.status.side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], DATA)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    duplicate = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=DATA
    )
    assert duplicate["reason"] == "already_configured"


async def test_reconfigure_preserves_identity_and_failed_attempt(hass, device_boundary):
    device, _, _ = device_boundary
    entry = await setup_entry(hass)
    original_entity = panel_entity(hass, 1)
    old_data = dict(entry.data)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    device.status.side_effect = ConnectionError()
    candidate = {"host": "127.0.0.2", "protocol_version": "3.5", "local_key": ""}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], candidate)
    assert result["errors"] == {"base": "cannot_connect"}
    assert dict(entry.data) == old_data
    device.status.side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], candidate)
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data["host"] == "127.0.0.2"
    assert entry.data["local_key"] == old_data["local_key"]
    assert entry.unique_id == "test-device"
    assert panel_entity(hass, 1) == original_entity


async def test_options_restore_and_unload(hass, device_boundary):
    mock_restore_cache(hass, [
        State("light.tuya_panel_lights_panel_1", STATE_OFF, {
            "hs_color": [210, 45], "brightness": 93,
        })
    ])
    entry = await setup_entry(hass)
    first = panel_entity(hass, 1)
    assert hass.states.get(first).state == STATE_OFF
    await hass.services.async_call("light", "turn_on", {"entity_id": first}, blocking=True)
    device_boundary[1].assert_awaited_with(1, 210, 45, 93)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"panel_count": 1}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert panel_entity(hass, 2) is None
    assert panel_entity(hass, 1) == first
    assert await hass.config_entries.async_unload(entry.entry_id)
    device_boundary[0].close.assert_called()


@pytest.mark.parametrize("flash_count", [1, 2])
@pytest.mark.parametrize("direction", ["ascending", "descending"])
async def test_blueprint_renamed_order_alert_and_shutdown(
    hass, freezer, device_boundary, flash_count, direction
):
    await setup_entry(hass)
    registry = er.async_get(hass)
    registry.async_update_entity(panel_entity(hass, 1), new_entity_id="light.zebra")
    registry.async_update_entity(panel_entity(hass, 2), new_entity_id="light.accent")
    await hass.async_block_till_done()
    await setup_timer(hass, flash_count=flash_count, direction=direction)
    commands = Mock()
    commands.attach_mock(device_boundary[1], "on")
    commands.attach_mock(device_boundary[2], "off")
    delays = watch_timer_delays(hass)
    timer = start_timer(hass)
    await delays.get()
    await tick(hass, freezer, 61)
    for _ in range(4 * flash_count + 1):
        await delays.get()
        await tick(hass, freezer, 1)
    await timer
    alert_start = next(
        index for index, command in enumerate(commands.mock_calls)
        if command[0] == "off"
    )
    expected = []
    order = (1, 2) if direction == "ascending" else (2, 1)
    for _ in range(flash_count):
        for panel in order:
            expected.extend([
                call.off(panel), call.on(panel, 0, 100, 255), call.off(panel)
            ])
    expected.extend(call.off(panel) for panel in order)
    assert commands.mock_calls[alert_start:] == expected
    assert hass.states.get("light.zebra").state == STATE_OFF
    assert hass.states.get("light.accent").state == STATE_OFF


@pytest.mark.parametrize(
    ("name", "extra_inputs", "expected_on", "expected_off"),
    [
        ("panel_shutdown", {}, None, True),
        ("panel_color_wave", {"interval": 1}, (1, 0, 100, 255), False),
        ("panel_progress", {}, (1, 120, 100, 128), False),
        ("panel_alternating_colors", {}, (1, 0, 100, 255), False),
    ],
)
async def test_standalone_blueprint_import_and_run(
    hass, freezer, device_boundary, name, extra_inputs, expected_on, expected_off
):
    await setup_entry(hass, count=1)
    source = Path(__file__).parents[2] / "blueprints/script/tuya_panel_lights" / f"{name}.yaml"
    target = Path(hass.config.path(f"blueprints/script/tuya_panel_lights/{name}.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    device_id = er.async_get(hass).async_get(panel_entity(hass, 1)).device_id
    assert await async_setup_component(hass, "script", {
        "script": {
            "panel_effect": {
                "use_blueprint": {
                    "path": f"tuya_panel_lights/{name}.yaml",
                    "input": {"target_device": device_id, **extra_inputs},
                }
            }
        }
    })
    await hass.async_block_till_done()
    assert hass.states.get("script.panel_effect") is not None
    if name == "panel_color_wave":
        delays = watch_timer_delays(hass, "script.panel_effect")
        task = hass.async_create_background_task(
            hass.services.async_call("script", "panel_effect", {}, blocking=True),
            "test panel wave",
        )
        await delays.get()
        await tick(hass, freezer, 1)
        await task
    else:
        await hass.services.async_call("script", "panel_effect", {}, blocking=True)
    if expected_on:
        device_boundary[1].assert_awaited_once_with(*expected_on)
    else:
        device_boundary[1].assert_not_awaited()
    if expected_off:
        device_boundary[2].assert_awaited_once_with(1)
    else:
        device_boundary[2].assert_not_awaited()


async def test_progress_call_overrides_device_then_uses_configured_defaults(
    hass, device_boundary
):
    await setup_entry(hass, count=1)
    other = MockConfigEntry(
        domain=DOMAIN, title="Other panels", unique_id="other-device",
        data={**DATA, "device_id": "other-device", "panel_count": 2},
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    first = registry.async_get(panel_entity(hass, 1)).device_id
    other_entity = registry.async_get_entity_id("light", DOMAIN, "other-device_panel_1")
    second = registry.async_get(other_entity).device_id
    source = Path(__file__).parents[2] / "blueprints/script/tuya_panel_lights/panel_progress.yaml"
    target = Path(hass.config.path("blueprints/script/tuya_panel_lights/panel_progress.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert await async_setup_component(hass, "script", {
        "script": {"panel_effect": {"use_blueprint": {
            "path": "tuya_panel_lights/panel_progress.yaml",
            "input": {"target_device": first, "default_progress": 0},
        }}}
    })
    await hass.async_block_till_done()
    await hass.services.async_call("script", "panel_effect", {
        "target_device": second, "direction": "descending", "progress_percent": 100,
        "color": [0, 0, 255], "brightness": 60,
    }, blocking=True)
    assert device_boundary[1].await_args_list == [
        call(2, 240, 100, 60), call(1, 240, 100, 60)
    ]
    device_boundary[1].reset_mock()
    await hass.services.async_call("script", "panel_effect", {}, blocking=True)
    device_boundary[1].assert_not_awaited()
    device_boundary[2].assert_awaited_once_with(1)


async def test_progress_invalid_override_logs_and_uses_configured_value(
    hass, device_boundary, caplog
):
    await setup_entry(hass, count=1)
    assert await async_setup_component(hass, "system_log", {})
    source = Path(__file__).parents[2] / "blueprints/script/tuya_panel_lights/panel_progress.yaml"
    target = Path(hass.config.path("blueprints/script/tuya_panel_lights/panel_progress.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    device_id = er.async_get(hass).async_get(panel_entity(hass, 1)).device_id
    assert await async_setup_component(hass, "script", {
        "script": {"panel_effect": {"use_blueprint": {
            "path": "tuya_panel_lights/panel_progress.yaml",
            "input": {"target_device": device_id, "default_progress": 100},
        }}}
    })
    await hass.async_block_till_done()
    await hass.services.async_call("script", "panel_effect", {
        "progress_percent": -5, "color": [0, 0, 255],
    }, blocking=True)
    device_boundary[1].assert_awaited_once_with(1, 240, 100, 255)
    assert "invalid progress_percent override" in caplog.text
    device_boundary[1].reset_mock()
    await hass.services.async_call("script", "panel_effect", {
        "target_device": "not-a-device",
    }, blocking=True)
    assert "Error script sequence: No light entities found" in caplog.text
    device_boundary[1].assert_not_awaited()
    device_boundary[2].assert_not_awaited()


@pytest.mark.parametrize("during_alert", [False, True])
async def test_blueprint_restart_stop_and_service_error(
    hass, freezer, device_boundary, during_alert
):
    await setup_entry(hass)
    await setup_timer(hass)
    delays = watch_timer_delays(hass)
    runs = []
    for _ in range(2):
        runs.append(start_timer(hass))
        await delays.get()
        if during_alert:
            await tick(hass, freezer, 61)
            await delays.get()
            await tick(hass, freezer, 1)
            await delays.get()
    assert runs[0].done()
    assert not runs[1].done()
    assert hass.states.get("script.panel_timer").state == "on"
    await hass.services.async_call(
        "script", "turn_off", {"entity_id": "script.panel_timer"}, blocking=True
    )
    outcomes = await asyncio.gather(*runs, return_exceptions=True)
    assert all(
        outcome is None or isinstance(outcome, asyncio.CancelledError)
        for outcome in outcomes
    )
    assert hass.states.get("script.panel_timer").state == STATE_OFF
    calls = device_boundary[1].await_count
    off_calls = device_boundary[2].await_count
    await tick(hass, freezer, 120)
    await hass.async_block_till_done()
    assert device_boundary[1].await_count == calls
    assert device_boundary[2].await_count == off_calls
    device_boundary[1].side_effect = PanelCommandError()
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("script", "panel_timer", {}, blocking=True)


async def test_blueprint_alert_off_failure_stops(hass, freezer, device_boundary):
    await setup_entry(hass)
    await setup_timer(hass)
    delays = watch_timer_delays(hass)
    timer = start_timer(hass)
    await delays.get()
    device_boundary[2].side_effect = PanelCommandError()
    await tick(hass, freezer, 61)
    with pytest.raises(HomeAssistantError):
        await timer
    device_boundary[2].assert_awaited_once_with(1)
