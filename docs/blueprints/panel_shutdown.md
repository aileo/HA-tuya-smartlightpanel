# Sequential shutdown

Turn off each individual panel in order without changing global device power.

## Installation

[![Import shutdown blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fmain%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_shutdown.yaml)

Alternatively, open **Settings > Automations & scenes > Blueprints > Import
Blueprint** and paste:

`https://github.com/aileo/HA-tuya-smartlightpanel/blob/main/blueprints/script/tuya_panel_lights/panel_shutdown.yaml`

Or copy [panel_shutdown.yaml](../../blueprints/script/tuya_panel_lights/panel_shutdown.yaml)
to `<config>/blueprints/script/tuya_panel_lights/panel_shutdown.yaml`, then
reload scripts; restart Home Assistant if it does not appear. Create a script
from the blueprint, select your Tuya Panel Lights device, configure it and save.

## Usage

Choose the direction (lowest index first by default, or highest first) and
delay between panels (default 2 seconds; range 1–10 seconds). Run the generated
script or call it from an automation. There is no delay after the final panel.

Optional per-run fields are `target_device` (Home Assistant device ID),
`direction` (`ascending` or `descending`) and `interval` (1–10 seconds).
For example:

```yaml
service: script.your_panel_shutdown
data:
  direction: descending
  interval: 1
```

Omitted fields use configured values. Invalid non-device overrides log a
warning and fall back to those values; an invalid device override or invalid
configured fallback stops the script. Overrides do not change saved settings.

See the [shared requirements, update guidance and limitations](../../README.md#ready-to-use-script-blueprints).
