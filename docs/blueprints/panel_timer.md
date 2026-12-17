# Sequential timer

Start every panel green, gradually change each panel to red in the selected
order, then blink and switch off the panels.

## Installation

[![Import timer blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Faileo%2FHA-tuya-smartlightpanel%2Fblob%2Fmain%2Fblueprints%2Fscript%2Ftuya_panel_lights%2Fpanel_timer.yaml)

Alternatively, open **Settings > Automations & scenes > Blueprints > Import
Blueprint** and paste:

`https://github.com/aileo/HA-tuya-smartlightpanel/blob/main/blueprints/script/tuya_panel_lights/panel_timer.yaml`

Or copy [panel_timer.yaml](../../blueprints/script/tuya_panel_lights/panel_timer.yaml)
to `<config>/blueprints/script/tuya_panel_lights/panel_timer.yaml`, then reload
scripts; restart Home Assistant if it does not appear. Create a script from the
blueprint, select your Tuya Panel Lights device, configure it and save.

The `main` URL tracks the latest blueprint independently of integration
releases. The older `v1.0.0` timer has no direction setting. Re-importing
replaces the blueprint for existing scripts; existing scripts default to
ascending order.

## Usage

| Setting | Default | Range |
| --- | --- | --- |
| Direction | Start to end | Lowest or highest panel index first |
| Default duration | 30 minutes | 1–180 minutes |
| Red blink sweeps | 5 | 1–20 |
| Alert phase duration | 2 seconds | 1–10 seconds |

Run the generated script or call it from an automation. Direction applies to
the countdown, alert sweeps and final shutdown. To override the duration for
one run, use the actual script entity ID:

```yaml
service: script.your_panel_timer
data:
  duration_minutes: 10
```

Omit `duration_minutes` to use the configured default. At the end of the
countdown, each alert sweep sends OFF, bright red ON, then OFF to each panel;
each off/on phase holds for the configured interval. Other panels stay red until
their first blink; later sweeps blink against an off background. A final
shutdown sends OFF again to each panel, with the interval between commands.
The initial setup, alerts, shutdown and command execution time are additional
to the countdown. Completion leaves the individual panels off.

For one run, the optional fields are `target_device` (Home Assistant device
ID), `direction` (`ascending` or `descending`), `duration_minutes`,
`flash_count` and `flash_interval`. Their ranges are the same as the settings
above. For example:

```yaml
service: script.your_panel_timer
data:
  direction: descending
  flash_count: 2
```

Omitted fields use configured values. Invalid non-device overrides, including
`duration_minutes`, log a warning and fall back to those values; an invalid
device override stops the script instead. An invalid configured fallback also
stops the script. Overrides do not change the saved settings.

Restarting begins a new timer; stopping it leaves the last commanded states.
See the [shared requirements and limitations](../../README.md#ready-to-use-script-blueprints).
