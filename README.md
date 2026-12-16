# Tuya Panel Lights for Home Assistant

## 1.0.0 stable

Install **v1.0.0**, restart Home Assistant, then separately import or update the
timer blueprint if needed. Prerelease opt-in is not required. Existing device
and entity identities are preserved on upgrade. Back up your configuration
before updating.

This release promotes rc2 without changing its integration or timer behavior.
See the
[tagged source and documentation](https://github.com/aileo/HA-tuya-smartlightpanel/tree/v1.0.0)
and [release notes](https://github.com/aileo/HA-tuya-smartlightpanel/releases/tag/v1.0.0).
The remaining panel fade is an accepted limitation; stable status does not
guarantee compatibility with other hardware. Marketplace installation and the
remaining physical acceptance checks are unobserved, not verified by CI.

## This project is AI-generated.

The source code and project structure were generated with the assistance of
GitHub Copilot, and are developed and validated through human testing and
review. Protocol research includes observations from a physical Tuya device.
AI-generated code may contain errors, incomplete implementations, or incorrect
assumptions. Review the code and test compatibility before relying on it.

## Compatibility and limitations

This custom integration is independent of the official Home Assistant Tuya
integration. It targets a Tuya Smart Panel Lights device with a local RAW
datapoint 61, tested at the protocol level with Tuya 3.5. Individual colour,
brightness and off control for panels 1-12 have been reported working by the
maintainer. This is not a compatibility guarantee for other models, firmware
or protocol versions. The configured panel count can be 1-12.
Home Assistant 2024.4 or newer is required. TinyTuya 1.22.0 is installed by
Home Assistant.

The integration creates one colour and brightness control per configured
panel, defaulting to six. Their states are
the **last commands sent**, not readings of actual panel state; they are
restored after restart when available. External controls, global power and
mode changes may make these states inaccurate. Until the first command or a
restored state, a panel's state is unknown.

Individual panel ON/OFF commands are sent separately for each panel. OFF state
and colour/brightness represent the last successfully issued commands, not
physical state feedback. The last colour and brightness are preserved while a
panel is off and restored after restart when available. A successful local
send does not confirm that the device applied the command. **Power on the whole
device using its own global control before controlling a panel:** turning on a
panel in Home Assistant does not power on the whole device.

Individual ON/OFF commands can still produce a visible fade on the device.
The integration does not control transition duration; `transition: 0` does not
disable that fade with this implementation. The timer sends distinct OFF/ON/OFF
commands, but does not guarantee physically instantaneous blinking.

## Installation and setup

Follow the steps in order. Choose one installation method: Marketplace, HACS,
or manual installation. You do not need to use more than one method.

### Before you start

1. Confirm that your Home Assistant version is 2024.4 or newer.
2. Confirm that your Tuya Smart Panel Lights device supports local control
   through RAW datapoint 61. Control for panels 1-12 has been reported working;
   other models or firmware are not confirmed to work.
3. Make sure the device is powered on and that Home Assistant can reach it over
   your network. Local communication was tested on TCP port 6668; network
   firewalls or isolation settings may prevent the connection.
4. Have administrator access to Home Assistant. For manual installation, also
   arrange a way to access the Home Assistant configuration directory and
   restart Home Assistant.

### Install from Marketplace (Home Assistant 2026.11 or newer)

Home Assistant 2026.11 and newer includes Marketplace, which replaces the
separately installed HACS integration.

1. In Home Assistant, open **Settings > Marketplace**.
2. Select **Add from link** and enter
   `https://github.com/aileo/HA-tuya-smartlightpanel`, then select **Add**.
   If Home Assistant asks for the content type, select **Integration**.
3. Open the **Tuya Panel Lights** repository page and select **Install**.
   Confirm the installation in the dialog.
4. Follow any restart prompt or repair shown by Home Assistant before setting
   up the integration.

See the [Home Assistant Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/)
for current interface details and custom-repository requirements.

### Install from HACS (Home Assistant 2026.10 or older)

HACS must already be installed and configured. If it is not, first follow the
[official HACS installation instructions](https://www.hacs.xyz/docs/use/download/download/)
for your Home Assistant installation type, then complete its setup and restart
Home Assistant as those instructions require.

1. Open **HACS** and select its three-dot menu.
2. Select **Custom repositories**.
3. Enter `https://github.com/aileo/HA-tuya-smartlightpanel` and choose
   **Integration** as the repository category.
4. Select **Add**, find **Tuya Panel Lights** in HACS, and install it.
5. Restart Home Assistant before adding the integration.

HACS interface labels may vary by version. See the [HACS custom repositories
instructions](https://www.hacs.xyz/docs/faq/custom_repositories/) if the
controls differ.

### Install manually (any supported Home Assistant version)

1. Find your Home Assistant configuration directory. Its location and file
   access method depend on how Home Assistant was installed; follow the
   [Home Assistant configuration-directory instructions](https://www.home-assistant.io/docs/configuration/)
   rather than assuming a particular path.
2. In that directory, create `custom_components` if it does not already exist.
3. Copy the repository's entire `custom_components/tuya_panel_lights` folder
   into `custom_components`. The resulting path must be
   `<Home Assistant configuration directory>/custom_components/tuya_panel_lights/manifest.json`.
   Do not add an extra nested `tuya_panel_lights` folder.
4. Restart Home Assistant.

### Add and configure the integration

1. Obtain the device ID, current IPv4 address, and local key for your device.
   The [TinyTuya local-key guide](https://github.com/jasonacox/tinytuya#setup-wizard---getting-local-keys)
   describes one method; the exact process depends on your Tuya account and
   device. The local key is a credential. Do not put it in source files or
   share it in issues, logs, screenshots, or network captures.
2. In Home Assistant, open **Settings > Devices & services > Add integration**.
   Search for and select **Tuya Panel Lights**.
3. Enter the device ID, its current IPv4 address, the local key, a protocol
   version, and the number of panels (1–12, default 6). The local key must be
   16 bytes. Protocol version **3.5** is the
   default and the version tested with this hardware; **3.3** and **3.4** are
   available but have not been verified for it.
4. Submit the form. Setup attempts a local connection and requires a valid
   status response before saving the configuration. If setup fails, see
   [Troubleshooting and compatibility reports](#troubleshooting-and-compatibility-reports)
   before retrying.
5. After setup, confirm that the configured panel light entities are available.
   Test one panel at a time and verify the physical result. A successful send
   is not confirmation that the device applied the command; individual panel
   state is not reported by the device.

TinyTuya is installed by Home Assistant; do not install it separately for this
integration. The local key is stored in the Home Assistant config entry. Protect
your Home Assistant storage and backups. No YAML or source-code edits are
required for configuration.

To change the panel count later, open the integration in **Settings → Devices
& services**, select **Configure**, and enter the new count. Reducing the
count removes the excess panel entities from the entity registry; increasing
it adds them again. Existing installations default to six panels.

To update the IP address, local key or protocol later, use the integration
entry's **Reconfigure** action. Leave the replacement key blank to retain the
stored key. A failed connection check leaves the previous configuration intact;
a successful change reloads the same entry without replacing its entities.

## Sequential timer script blueprint

[![Import timer blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fv1.0.0%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_timer.yaml)

The [panel timer blueprint](blueprints/script/tuya_panel_lights/panel_timer.yaml)
provides a reusable script: all panels start green, each progresses from green
to red, and then sends each panel OFF/red ON/OFF commands in numeric-order
sweeps, followed by a final sequential shutdown pass. Visible panel fades may
remain; the blueprint cannot override them.
It requires **Tuya Panel Lights v1.0.0-rc1 or newer** and Home Assistant 2024.4 or
newer. Power on the whole device using its global control before starting.
The script switches off individual panels, not the device's global power.

**Updating an existing blueprint:** use the import button above or the v1.0.0 URL
below to replace or re-import it separately. An rc1 copy keeps its old dim/bright
alert until updated; installing the integration alone does not change it. An
rc2 copy already has the same timer behavior as v1.0.0. Replacing an imported
blueprint affects all scripts based on it. Published RC tags are unchanged.

### Install and create a timer

Blueprints are installed separately; installing or updating this integration
does not install the example automatically.

1. Select the **Import timer blueprint** button above, choose your Home Assistant
   instance, preview and confirm the import.
2. Alternatively, open **Settings > Automations & scenes > Blueprints > Import
   Blueprint** and paste
   `https://github.com/aileo/HA-tuya-smartlightpanel/blob/v1.0.0/blueprints/script/tuya_panel_lights/panel_timer.yaml`.
3. Alternatively, copy that file into
   `<config>/blueprints/script/tuya_panel_lights/panel_timer.yaml`, then reload
   scripts. If it does not appear in the blueprint list, restart Home Assistant.
4. Create a script from the blueprint. Select the **Tuya Panel Lights** device
   (not a separate official Tuya device), configure the settings, and save it.
5. Run the generated script from Home Assistant or call it from an automation.
   Starting it again restarts the entire timer, including during the end alert.

| Setting | Default | Range |
| --- | --- | --- |
| Countdown duration | 30 minutes | 1-180 minutes |
| Red blink sweeps | 5 | 1-20 |
| Alert phase duration | 2 seconds | 1-10 seconds |

Each sweep visits every panel once in numeric order. The current panel is sent
an OFF command, holds for the configured interval, is sent bright red (255),
holds again, then is sent OFF before the next panel is visited. Other panels remain
red until their first blink; later sweeps blink against an off background.
There is no extra hold after that final off command.

After all sweeps, the final shutdown pass sends an off command to every panel
again in numeric order, with the same interval between commands. This pass is
retained even though the panels already ended their blinks off. Timing defaults
and ranges are unchanged. Each sweep has two holds per panel, so total alert
duration scales with the panel count as well as the sweep count.

The countdown excludes the initial green setup, end alert and shutdown.
Commands are intentionally sequential and rate-limited, not simultaneous;
service execution adds to the configured phase hold times.

Panels are ordered by the integration's stable `panel_index` attribute:
1, 2, ..., 10, 11, 12, rather than alphabetically. Renaming entity IDs or display
names does not change this order. Only this integration's panels on the selected
device are controlled. Missing/duplicate indices and unavailable panels produce
an error instead of silently choosing a different order.
The numerical order need not match physical placement. Invalid inputs or failed commands
stop the script with an error; inspect its **Traces** for details.

To override the countdown duration for one run, call the generated script using
its actual entity ID, for example:

```yaml
service: script.your_panel_timer
data:
  duration_minutes: 10
```

Omit `duration_minutes` to use the blueprint's configured default. The script
does not restore previous colours; restarting starts again at green,
and completion leaves all individual panels off.

For later blueprint changes, update the integration first if a new minimum
version is required, then import the newer published blueprint URL. Re-importing
an imported blueprint replaces its definition and affects scripts based on it.
Updating the integration alone does not update a blueprint. Stopping a running
timer leaves panels at their last commanded state; it does not restore colours
or complete the end alert.

## Protocol notes

Physical testing confirmed local TinyTuya 3.5 communication on TCP 6668 and
that 13-byte Base64 RAW values sent to DP 61 with `nowait=True` change an
individual panel's colour or switch it off. The device returns an empty
response. Hexadecimal text is not accepted in place of Base64. Whether DP 21
must already be set to `colour` is **unknown**; this integration does not
change it or any other global datapoint.

The payload starts with `00 01 00 0c`, followed by operation byte `01` for
colour/ON or `02` for OFF, big-endian unsigned 16-bit hue, saturation and
brightness, then marker `81` and panel index (1-12). OFF
commands zero bytes 5-10. For colour commands, Home Assistant hue (0-360),
saturation (0-100) and brightness (0-255) are converted to the device's
unsigned 16-bit values;
saturation and brightness are scaled to 0-1000 and rounded. No additional
semantics are inferred, and individual states are not read from standard
datapoints.

For example, panel 3 OFF is `AAEADAIAAAAAAACBAw==`. No global datapoint is
used for individual OFF.

## Manual hardware testing

1. Back up your Home Assistant configuration and ensure the device is powered
   on. Record its global mode using its normal controls, without sharing
   credentials or network details.
2. Configure the integration, then change the hue, saturation and brightness of
   one panel. Verify visually that only that panel changes. Repeat for all
   configured panels.
3. Switch one panel off, confirm other panels remain unchanged, then switch it
   on and verify its last colour and brightness are restored.
4. Check behavior in different global modes using the normal device controls;
   the integration itself never switches modes. Report whether colour mode was
   necessary, without assuming that it is.
5. Restart Home Assistant and check that the displayed last commanded values
   return, including colour and brightness for an off panel. Change the device
   externally and confirm that displayed values are not live feedback.
6. Test a disconnected device and confirm a command reports an error. Reconnect
   and retry. Do not rely on the controls for safety-critical use.

## Troubleshooting and compatibility reports

- **Cannot connect:** Check the credentials, protocol version, device power,
  network reachability and local TCP port 6668. A valid status response is
  required at setup. Some devices or firmware may reject local connections.
- **Command succeeds but nothing changes:** Check global power and mode using
  the device's normal controls. The device does not acknowledge the panel
  command, and compatibility or the mode requirement may differ.
- **Panel order differs:** The mapping uses indices 1–12; physical layout
  and numbering may vary by device.
- **Displayed state differs:** This is expected after an external or global
  change; individual panel state cannot currently be read.

Please open a GitHub issue with the device model, firmware, Home Assistant
version, observed panel behavior and relevant sanitized error messages. Never
include device IDs, local keys, IP addresses, network details or packet
captures.

## Development

In a Python environment, install test dependencies with
`python -m pip install -r tests/requirements.txt`, then run
`python -m unittest discover -s tests -v`. Blueprint checks parse YAML and
simulate its templates and action sequence; integration tests use simulated
devices. Neither establishes physical-device compatibility or replaces
importing and running the blueprint in Home Assistant.

Real Home Assistant smoke tests run separately on Linux to avoid contaminating
HA with the fast tests' stubs. The CI targets are 2024.4.0 (Python 3.12) and
2026.12.2 (Python 3.14). Commands and release instructions are in
[AGENT.md](AGENT.md); changes for this candidate are in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE).
