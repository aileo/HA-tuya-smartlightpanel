# Alternating colors

Apply one color to odd-numbered panel indices and another to even indices,
regardless of entity names or gaps in numbering.

## Installation

[![Import alternating colors blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fmain%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_alternating_colors.yaml)

Alternatively, open **Settings > Automations & scenes > Blueprints > Import
Blueprint** and paste:

`https://github.com/aileo/HA-tuya-smartlightpanel/blob/main/blueprints/script/tuya_panel_lights/panel_alternating_colors.yaml`

Or copy [panel_alternating_colors.yaml](../../blueprints/script/tuya_panel_lights/panel_alternating_colors.yaml)
to `<config>/blueprints/script/tuya_panel_lights/panel_alternating_colors.yaml`,
then reload scripts; restart Home Assistant if it does not appear. Create a
script from the blueprint, select your Tuya Panel Lights device, configure it
and save.

## Usage

Choose an odd-panel color (red by default), an even-panel color (blue by
default) and brightness (255 by default, range 1–255). Run the generated script
or call it from an automation.

Optional per-run fields are `target_device` (Home Assistant device ID),
`odd_color` and `even_color` (RGB lists), and `brightness` (1–255).
For example:

```yaml
service: script.your_alternating_colors
data:
  odd_color: [255, 255, 0]
  even_color: [0, 0, 255]
  brightness: 128
```

Omitted fields use configured values. Invalid non-device overrides log a
warning and fall back to those values; an invalid device override or invalid
configured fallback stops the script. Overrides do not change saved settings.

See the [shared requirements, update guidance and limitations](../../README.md#ready-to-use-script-blueprints).
