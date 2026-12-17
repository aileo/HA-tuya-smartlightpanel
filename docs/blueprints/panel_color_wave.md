# Color wave

Sweep a chosen color across the panels, either accumulating lit panels or
lighting one panel at a time.

## Installation

[![Import color wave blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fmain%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_color_wave.yaml)

Alternatively, open **Settings > Automations & scenes > Blueprints > Import
Blueprint** and paste:

`https://github.com/aileo/HA-tuya-smartlightpanel/blob/main/blueprints/script/tuya_panel_lights/panel_color_wave.yaml`

Or copy [panel_color_wave.yaml](../../blueprints/script/tuya_panel_lights/panel_color_wave.yaml)
to `<config>/blueprints/script/tuya_panel_lights/panel_color_wave.yaml`, then
reload scripts; restart Home Assistant if it does not appear. Create a script
from the blueprint, select your Tuya Panel Lights device, configure it and save.

## Usage

| Setting | Default | Options or range |
| --- | --- | --- |
| Starting direction | Start to end | Lowest or highest index first |
| Wave style | Cumulative | Cumulative or one panel at a time |
| Alternate direction between passes | Off | On or off |
| Color | Red | RGB color |
| Brightness | 255 | 1–255 |
| Time per panel | 2 seconds | 1–10 seconds |
| One-way passes | 1 | 1–20 |

Run the generated script or call it from an automation. Cumulative mode leaves
visited panels lit; repeated passes may not visibly change panels already set
to the chosen color. One-panel-at-a-time mode first turns all panels off, then
lights and turns off each panel, including the last. The time per panel is held
after each ON command. Bounce alternates direction on successive one-way
passes; the pass count is not doubled.

Optional per-run fields are `target_device` (Home Assistant device ID),
`direction` (`ascending` or `descending`), `wave_style` (`cumulative` or
`moving`), `bounce` (true or false), `color` (an RGB list), `brightness`,
`interval` and `passes`. Numeric ranges are the same as the settings above.
For example:

```yaml
service: script.your_panel_wave
data:
  wave_style: moving
  color: [0, 0, 255]
  bounce: true
  passes: 2
```

Omitted fields use configured values. Invalid non-device overrides log a
warning and fall back to those values; an invalid device override or invalid
configured fallback stops the script. Overrides do not change saved settings.

See the [shared requirements, update guidance and limitations](../../README.md#ready-to-use-script-blueprints).
