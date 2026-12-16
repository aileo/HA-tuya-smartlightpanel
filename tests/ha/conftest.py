"""Real Home Assistant fixtures; only the local device boundary is mocked."""

from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture(autouse=True)
def device_boundary(enable_custom_integrations):
    device = Mock()
    device.status.return_value = {"dps": {}}
    device.set_value.return_value = None
    with (
        patch(
            "custom_components.tuya_panel_lights.coordinator.create_device",
            return_value=device,
        ),
        patch(
            "custom_components.tuya_panel_lights.coordinator.PanelCoordinator.async_send",
            new_callable=AsyncMock,
        ) as send,
        patch(
            "custom_components.tuya_panel_lights.coordinator.PanelCoordinator.async_send_off",
            new_callable=AsyncMock,
        ) as off,
    ):
        yield device, send, off
