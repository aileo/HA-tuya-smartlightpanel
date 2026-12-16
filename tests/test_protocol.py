"""Hardware-independent tests of panel commands."""

import base64
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock

root = Path(__file__).parents[1] / "custom_components/tuya_panel_lights"
package = types.ModuleType("protocol_test")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
spec = importlib.util.spec_from_file_location("protocol_test.protocol", root / "protocol.py")
protocol = importlib.util.module_from_spec(spec)
spec.loader.exec_module(protocol)


class ProtocolTests(unittest.TestCase):
    def test_confirmed_physical_device_payload(self):
        expected = "AAEADAEArAPoA+iBAQ=="
        payload = protocol.encode_panel_command(1, 172, 100, 255)
        self.assertEqual(payload, expected)
        self.assertEqual(
            base64.b64decode(payload),
            bytes.fromhex("00 01 00 0c 01 00 ac 03 e8 03 e8 81 01"),
        )

        device = Mock()
        device.set_value.return_value = None
        protocol.send_panel_command(device, 1, 172, 100, 255)
        device.set_value.assert_called_once_with(61, expected, nowait=True)

    def test_payload_and_conversion(self):
        payload = protocol.encode_panel_command(3, 180, 50, 128)
        self.assertEqual(
            base64.b64decode(payload),
            bytes.fromhex("00 01 00 0c 01 00 b4 01 f4 01 f6 81 03"),
        )
        self.assertEqual(
            base64.b64decode(protocol.encode_panel_command(1, 360, 100, 255)),
            bytes.fromhex("00 01 00 0c 01 01 68 03 e8 03 e8 81 01"),
        )

    def test_panel_mapping(self):
        for panel in range(1, 13):
            with self.subTest(panel=panel):
                self.assertEqual(
                    base64.b64decode(protocol.encode_panel_command(panel, 0, 0, 0))[-1],
                    panel,
                )

    def test_off_payloads_for_all_panels(self):
        for panel in range(1, 7):
            with self.subTest(panel=panel):
                payload = protocol.encode_panel_off_command(panel)
                self.assertEqual(
                    base64.b64decode(payload),
                    bytes.fromhex(f"00 01 00 0c 02 00 00 00 00 00 00 81 {panel:02x}"),
                )

    def test_confirmed_panel_three_off_regression_vector(self):
        expected = "AAEADAIAAAAAAACBAw=="
        self.assertEqual(protocol.encode_panel_off_command(3), expected)

        device = Mock()
        device.set_value.return_value = None
        protocol.send_panel_off_command(device, 3)
        device.set_value.assert_called_once_with(61, expected, nowait=True)

    def test_off_command_rejects_invalid_panel_and_reports_send_errors(self):
        for panel in (0, 13, True, 1.0):
            with self.subTest(panel=panel), self.assertRaises(ValueError):
                protocol.encode_panel_off_command(panel)

        device = Mock()
        device.set_value.return_value = {"Error": "unavailable"}
        with self.assertRaises(protocol.PanelCommandError):
            protocol.send_panel_off_command(device, 3)
        device.set_value.side_effect = TimeoutError()
        with self.assertRaises(protocol.PanelCommandError):
            protocol.send_panel_off_command(device, 3)

    def test_invalid_values(self):
        for args in (
            (0, 0, 0, 0), (13, 0, 0, 0), (True, 0, 0, 0),
            (1, -1, 0, 0), (1, 361, 0, 0), (1, 0, 101, 0),
            (1, 0, 0, 256), (1, float("nan"), 0, 0), (1, 0, "0", 0),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                protocol.encode_panel_command(*args)

    def test_send_and_errors(self):
        device = Mock()
        device.set_value.return_value = None
        protocol.send_panel_command(device, 2, 0, 100, 255)
        device.set_value.assert_called_once_with(
            61, protocol.encode_panel_command(2, 0, 100, 255), nowait=True
        )
        device.set_value.return_value = {"Error": "unavailable"}
        with self.assertRaises(protocol.PanelCommandError):
            protocol.send_panel_command(device, 2, 0, 100, 255)
        device.set_value.side_effect = TimeoutError()
        with self.assertRaises(protocol.PanelCommandError):
            protocol.send_panel_command(device, 2, 0, 100, 255)


if __name__ == "__main__":
    unittest.main()
