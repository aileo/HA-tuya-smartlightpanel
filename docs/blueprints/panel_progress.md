# Progress display

Display a percentage using fully lit panels and a proportionally dimmed next
panel; remaining panels are switched off.

## Installation

[![Import progress blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fmain%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_progress.yaml)

Alternatively, open **Settings > Automations & scenes > Blueprints > Import
Blueprint** and paste:

`https://github.com/aileo/HA-tuya-smartlightpanel/blob/main/blueprints/script/tuya_panel_lights/panel_progress.yaml`

Or copy [panel_progress.yaml](../../blueprints/script/tuya_panel_lights/panel_progress.yaml)
to `<config>/blueprints/script/tuya_panel_lights/panel_progress.yaml`, then
reload scripts; restart Home Assistant if it does not appear. Create a script
from the blueprint, select your Tuya Panel Lights device, configure it and save.

## Usage

Choose direction (lowest index first by default), default progress (50%, range
0–100%), color (green by default) and full-panel brightness (255 by default,
range 1–255). Brightness of a fractional panel is rounded to the nearest
integer; a fraction rounding to zero is off.

Run the generated script, or call it from an automation with an optional
override, using its actual entity ID:

```yaml
service: script.your_panel_progress
data:
  progress_percent: 37.5
  color: [0, 0, 255]
```

The optional fields are `target_device` (Home Assistant device ID), `direction`
(`ascending` or `descending`), `progress_percent`, `color` (an RGB list), and
`brightness`. Ranges are the same as the settings above. For example, to choose
a device dynamically, include `target_device: "{{ device_id('light.example_panel') }}"`
in the call data.

Omitted fields use configured values. Invalid non-device overrides, including
`progress_percent`, log a warning and fall back to those values; an invalid
device override or invalid configured fallback stops the script. Overrides do
not change saved settings.

See the [shared requirements, update guidance and limitations](../../README.md#ready-to-use-script-blueprints).
