# Tuya Panel Lights for Home Assistant

## This project is AI-generated.

The source code and project structure were generated with the assistance of
GitHub Copilot, and are developed and validated through human testing and
review. Protocol research includes observations from a physical Tuya device.
AI-generated code may contain errors, incomplete implementations, or incorrect
assumptions. Review the code and test compatibility before relying on it.

## Compatibility and limitations

This custom integration is independent of the official Home Assistant Tuya
integration. It targets a Tuya Smart Panel Lights device with six panels and a
local RAW datapoint 61, tested at the protocol level with Tuya 3.5. Other
devices, firmware versions, panel counts and protocol versions may not work.
Home Assistant 2024.4 or newer is required. TinyTuya 1.22.0 is installed by
Home Assistant.

The integration creates six colour and brightness controls. Their states are
the **last commands sent**, not readings of actual panel state; they are
restored after restart when available. External controls, global power and
mode changes may make these states inaccurate. Until the first command or a
restored state, a panel's state is unknown.

Individual panel on/off has not been verified. A colour command is displayed
as on after sending, but this does not verify physical power. Turning off an
individual panel is deliberately unsupported and raises an error, including
when Home Assistant translates zero brightness into an off command. Use the
device's own global control to turn it off. A successful local send does not
confirm that the device applied the command.

## Installation

### HACS

1. In HACS, add `https://github.com/aileo/HA-tuya-smartlightpanel` as a
   custom repository of type **Integration**.
2. Install **Tuya Panel Lights** and restart Home Assistant.

### Manual

1. Copy `custom_components/tuya_panel_lights` into your Home Assistant
   configuration directory's `custom_components` directory.
2. Restart Home Assistant.

## Credentials and configuration

Obtain your device's Tuya device ID and local key using a method appropriate
to your device and account. For example, consult the
[TinyTuya documentation](https://github.com/jasonacox/tinytuya#setup-wizard---getting-local-keys)
on obtaining local keys through the Tuya developer platform. Find the device's
current IPv4 address in your router or DHCP server. The local key is a
sensitive credential; do not share it in issues, logs, screenshots or backups.

In Home Assistant, go to **Settings → Devices & services → Add integration**,
choose **Tuya Panel Lights**, and enter the device ID, IPv4 address, 16-byte
local key and protocol version. The default is 3.5; 3.3 and 3.4 are offered
but have not been verified for this hardware. Setup checks for a valid local
status response. The key is stored in the Home Assistant config entry; protect
your Home Assistant storage and backups. No source edits are needed.

## Protocol notes

Physical testing confirmed local TinyTuya 3.5 communication on TCP 6668 and
that a 13-byte Base64 RAW value sent to DP 61 with `nowait=True` changes an
individual panel's colour. The device returns an empty response. Hexadecimal
text is not accepted in place of Base64. Whether DP 21 must already be set to
`colour` is **unknown**; this integration does not change it or any other
global datapoint.

The current payload interpretation uses five leading bytes `00 01 00 0c 01`,
then big-endian unsigned 16-bit hue, saturation and brightness, then `81` and
the panel index (1–6). Paint mode `01`, gradient flag `00`, the constant `0c`,
segment flag `01` and marker `81` are observed values. The first byte `00` is
an assumption: its value and meaning are not established by the available
protocol description. The exact meanings of undocumented fields remain
unknown. Hue is assumed to be 0–360; saturation and brightness use 0–1000.
Home Assistant saturation (0–100) and brightness (0–255) are scaled and rounded
to the device range. The integration does not infer extra semantics from the
unknown fields or read individual states from standard datapoints.

## Manual hardware testing

1. Back up your Home Assistant configuration and ensure the device is powered
   on. Record its global mode using its normal controls, without sharing
   credentials or network details.
2. Configure the integration, then change the hue, saturation and brightness of
   one panel. Verify visually that only that panel changes. Repeat for all six.
3. Check behavior in different global modes using the normal device controls;
   the integration itself never switches modes. Report whether colour mode was
   necessary, without assuming that it is.
4. Restart Home Assistant and check that the displayed last commanded values
   return. Change the device externally and confirm that the displayed values
   are not presented as live feedback.
5. Test a disconnected device and confirm a command reports an error. Reconnect
   and retry. Do not rely on the controls for safety-critical use.

## Troubleshooting and compatibility reports

- **Cannot connect:** Check the credentials, protocol version, device power,
  network reachability and local TCP port 6668. A valid status response is
  required at setup. Some devices or firmware may reject local connections.
- **Command succeeds but nothing changes:** Check global power and mode using
  the device's normal controls. The device does not acknowledge the panel
  command, and compatibility or the mode requirement may differ.
- **Panel order differs:** The mapping is fixed to indices 1–6; physical layout
  and numbering may vary by device.
- **Displayed state differs:** This is expected after an external or global
  change; individual panel state cannot currently be read.

Please open a GitHub issue with the device model, firmware, Home Assistant
version, observed panel behavior and relevant sanitized error messages. Never
include device IDs, local keys, IP addresses, network details or packet
captures.

## Development

Install TinyTuya 1.22.0 in a Python environment, then run
`python -m unittest discover -s tests -v`. The tests use simulated devices and
do not establish physical-device compatibility.

## License

[MIT](LICENSE).
