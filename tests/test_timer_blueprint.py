"""Offline blueprint template/sequence checks, not a Home Assistant runtime."""

from datetime import datetime, timezone
from pathlib import Path
import re
import types
import unittest

from jinja2.nativetypes import NativeEnvironment
from jinja2.sandbox import SandboxedEnvironment
import yaml


class BlueprintInput(str):
    pass


class BlueprintLoader(yaml.SafeLoader):
    pass


BlueprintLoader.add_constructor(
    "!input", lambda loader, node: BlueprintInput(loader.construct_scalar(node))
)
def load_blueprint(name):
    return yaml.load(
        (Path(__file__).parents[1]
         / "blueprints/script/tuya_panel_lights" / f"{name}.yaml").read_text(),
        Loader=BlueprintLoader,
    )


BLUEPRINT = load_blueprint("panel_timer")


class TemplateEnvironment(SandboxedEnvironment, NativeEnvironment):
    pass


class ScriptStopped(Exception):
    pass


class TimerRun:
    """Execute only the action types used by this blueprint with a fake clock."""

    def __init__(self, panels=6, inputs=None, fields=None, blueprint=BLUEPRINT):
        self.blueprint = blueprint
        self.entities = [f"light.room_panel_{number}" for number in range(1, panels + 1)]
        self.device_entities = sorted(self.entities) + ["sensor.room_status"]
        self.indices = {entity: index for index, entity in enumerate(self.entities, 1)}
        self.unavailable = set()
        self.clock = 1000000.0
        self.events = []
        self.warnings = []
        self.fail_off = None
        self.environment = TemplateEnvironment()
        self.templates = {}
        self.environment.tests["match"] = (
            lambda value, pattern: re.match(pattern, value) is not None
        )
        self.environment.filters["state_attr"] = self.state_attr
        self.inputs = {
            key: value["default"]
            for key, value in blueprint["blueprint"]["input"].items()
            if "default" in value
        }
        self.inputs["target_device"] = "test-device"
        self.inputs.update(inputs or {})
        self.context = {
            "now": lambda: datetime.fromtimestamp(self.clock, timezone.utc),
            "device_entities": lambda device: self.device_entities
            if device == "test-device" else [],
            "integration_entities": lambda integration: list(self.indices),
            "state_attr": self.state_attr,
            "states": lambda entity: (
                "unavailable" if entity in self.unavailable else "unknown"
            ),
            **(fields or {}),
        }
        self.variables(blueprint["variables"])

    def state_attr(self, entity, attribute):
        return self.indices.get(entity) if attribute == "panel_index" else None

    def render(self, value):
        if isinstance(value, BlueprintInput):
            return self.inputs[value]
        if isinstance(value, str) and ("{{" in value or "{%" in value):
            if value not in self.templates:
                self.templates[value] = self.environment.from_string(value)
            return self.templates[value].render(self.context)
        if isinstance(value, list):
            return [self.render(item) for item in value]
        if isinstance(value, dict):
            return {key: self.render(item) for key, item in value.items()}
        return value

    def variables(self, values):
        for key, value in values.items():
            self.context[key] = self.render(value)

    def conditions(self, conditions):
        return all(self.render(item["value_template"]) for item in conditions)

    def run(self, sequence=None):
        for action in self.blueprint["sequence"] if sequence is None else sequence:
            if "variables" in action:
                self.variables(action["variables"])
            elif "if" in action:
                if self.conditions(action["if"]):
                    self.run(action["then"])
                elif "else" in action:
                    self.run(action["else"])
            elif "stop" in action:
                if not action["error"]:
                    raise AssertionError("Validation must report an error")
                raise ScriptStopped(action["stop"])
            elif "service" in action:
                if action["service"] == "system_log.write":
                    self.warnings.append(self.render(action["data"]))
                    continue
                target = self.render(action["target"]["entity_id"])
                if action["service"] == "light.turn_off" and target == self.fail_off:
                    raise RuntimeError("Could not send panel command")
                self.events.append({
                    "service": action["service"],
                    "target": target,
                    "data": self.render(action.get("data", {})),
                    "time": self.clock,
                })
                self.clock += 0.073
            elif "delay" in action:
                seconds = self.render(action["delay"]["seconds"])
                if not 0 < seconds <= 10:
                    raise AssertionError(f"Invalid delay {seconds}")
                self.events.append({"delay": seconds, "time": self.clock})
                self.clock += seconds
            elif "repeat" in action:
                self.repeat(action["repeat"])
            else:
                raise AssertionError(f"Unsupported test action: {action}")

    def repeat(self, action):
        previous = self.context.get("repeat")
        try:
            if "while" in action:
                for index in range(1, 20000):
                    if not self.conditions(action["while"]):
                        break
                    self.context["repeat"] = types.SimpleNamespace(index=index)
                    self.run(action["sequence"])
                else:
                    raise AssertionError("Timer failed to terminate")
            else:
                items = (
                    self.render(action["for_each"]) if "for_each" in action
                    else range(self.render(action["count"]))
                )
                for index, item in enumerate(items, start=1):
                    self.context["repeat"] = types.SimpleNamespace(
                        index=index, item=item
                    )
                    self.run(action["sequence"])
        finally:
            self.context["repeat"] = previous


class TimerBlueprintTests(unittest.TestCase):
    def test_numeric_countdown_order_and_elapsed_time(self):
        for panels, duration in ((1, 1), (6, 30), (11, 1), (12, 180)):
            with self.subTest(panels=panels, duration=duration):
                run = TimerRun(panels, inputs={"default_duration": duration})
                run.run()
                initial = run.events[0]
                self.assertEqual(initial["target"], run.entities)
                self.assertEqual(initial["data"], {
                    "hs_color": [120, 100], "brightness": 255
                })
                alert_start = next(
                    index for index, event in enumerate(run.events)
                    if event.get("service") == "light.turn_off"
                )
                countdown = [
                    event for event in run.events[:alert_start] if "service" in event
                    and isinstance(event["target"], str)
                    and event["service"] == "light.turn_on"
                ]
                order = list(dict.fromkeys(event["target"] for event in countdown))
                self.assertEqual(order, run.entities)
                for entity in run.entities:
                    hues = [
                        event["data"]["hs_color"][0] for event in countdown
                        if event["target"] == entity
                    ]
                    self.assertGreater(len(hues), 2)
                    self.assertEqual(hues, sorted(hues, reverse=True))
                    self.assertTrue(all(0 <= hue <= 120 for hue in hues))
                    self.assertEqual(hues[-1], 0)
                self.assertAlmostEqual(
                    run.events[alert_start]["time"] - run.context["timer_start"],
                    duration * 60, delta=0.1,
                )

    def test_alert_configuration_then_individual_shutdown(self):
        for panels, count, hold in ((1, 1, 1), (3, 3, 1.5), (6, 5, 2), (12, 20, 10)):
            with self.subTest(panels=panels, count=count, hold=hold):
                run = TimerRun(panels=panels, inputs={
                    "default_duration": 1,
                    "flash_count": count,
                    "flash_interval": hold,
                })
                run.run()
                alert_start = next(
                    index for index, event in enumerate(run.events)
                    if event.get("service") == "light.turn_off"
                )
                alert_end = alert_start + count * panels * 5
                alert = run.events[alert_start:alert_end]
                for index, entity in enumerate(run.entities * count):
                    off, off_hold, bright, bright_hold, final_off = (
                        alert[index * 5:index * 5 + 5]
                    )
                    for event in (off, final_off):
                        self.assertEqual(event["service"], "light.turn_off")
                        self.assertEqual(event["target"], entity)
                        self.assertEqual(event["data"], {})
                    self.assertEqual(bright["service"], "light.turn_on")
                    self.assertEqual(bright["target"], entity)
                    self.assertEqual(bright["data"], {
                        "hs_color": [0, 100], "brightness": 255
                    })
                    self.assertEqual(off_hold["delay"], hold)
                    self.assertEqual(bright_hold["delay"], hold)
                self.assertFalse(any(
                    event.get("data", {}).get("brightness") == 25
                    for event in run.events
                ))
                shutdown = run.events[alert_end:]
                self.assertEqual(len(shutdown), 2 * len(run.entities) - 1)
                for index, entity in enumerate(run.entities):
                    event = shutdown[index * 2]
                    self.assertEqual(event["service"], "light.turn_off")
                    self.assertEqual(event["target"], entity)
                    if index < len(run.entities) - 1:
                        self.assertEqual(shutdown[index * 2 + 1]["delay"], hold)
                self.assertEqual(run.events[-1]["service"], "light.turn_off")

    def test_duration_override_and_fractional_tail(self):
        run = TimerRun(fields={"duration_minutes": 1})
        run.run()
        self.assertEqual(run.context["total_duration"], 1)
        self.assertTrue(any(0 < event.get("delay", 10) < 1 for event in run.events))

    def test_invalid_inputs_stop_before_commands(self):
        cases = [
            ({"target_device": value}, {}, "Select")
            for value in ("", None)
        ] + [
            ({"default_duration": 0}, {}, "Duration"),
            ({"flash_count": 0}, {}, "Flash count"),
            ({"flash_count": 21}, {}, "Flash count"),
            ({"flash_count": 1.5}, {}, "Flash count"),
            ({"flash_count": "invalid"}, {}, "Flash count"),
            ({"flash_interval": 0}, {}, "phase duration"),
            ({"flash_interval": 11}, {}, "phase duration"),
            ({"flash_interval": "invalid"}, {}, "phase duration"),
        ]
        for inputs, fields, message in cases:
            with self.subTest(inputs=inputs, fields=fields):
                run = TimerRun(inputs=inputs, fields=fields)
                with self.assertRaisesRegex(ScriptStopped, message):
                    run.run()
                self.assertEqual(run.events, [])

    def test_renamed_panels_keep_physical_order_and_ignore_other_integrations(self):
        run = TimerRun(panels=3, inputs={"default_duration": 1})
        run.entities = ["light.zebra", "light.accent", "light.left"]
        run.indices = dict(zip(run.entities, (1, 2, 3)))
        run.device_entities = ["light.other_integration", *reversed(run.entities)]
        run.run()
        self.assertEqual(run.events[0]["target"], run.entities)
        self.assertEqual(
            [event["target"] for event in run.events
             if event.get("service") == "light.turn_off"],
            [
                entity for _ in range(run.inputs["flash_count"])
                for entity in run.entities for _ in range(2)
            ] + run.entities,
        )

    def test_empty_device_invalid_metadata_and_unavailable_report_errors(self):
        for problem, message in (
            ("empty", "No light entities"),
            ("missing", "metadata"),
            ("invalid", "metadata"),
            ("duplicate", "Duplicate"),
            ("unavailable", "unavailable"),
        ):
            with self.subTest(problem=problem):
                run = TimerRun()
                if problem == "empty":
                    run.device_entities = ["sensor.room_status"]
                elif problem == "missing":
                    run.indices[run.entities[0]] = None
                elif problem == "invalid":
                    run.indices[run.entities[0]] = 13
                elif problem == "duplicate":
                    run.indices[run.entities[0]] = 2
                else:
                    run.unavailable.add(run.entities[0])
                with self.assertRaisesRegex(ScriptStopped, message):
                    run.run()
                self.assertEqual(run.events, [])

    def test_off_failure_is_not_swallowed(self):
        run = TimerRun(inputs={"default_duration": 1})
        run.fail_off = run.entities[1]
        with self.assertRaisesRegex(RuntimeError, "Could not send panel command"):
            run.run()
        off_targets = [
            event["target"] for event in run.events
            if event.get("service") == "light.turn_off"
        ]
        self.assertEqual(off_targets, [run.entities[0], run.entities[0]])

    def test_reverse_direction_applies_to_every_stage(self):
        run = TimerRun(panels=3, inputs={
            "default_duration": 1, "flash_count": 1, "direction": "descending"
        })
        run.run()
        expected = list(reversed(run.entities))
        alert_start = next(
            i for i, event in enumerate(run.events)
            if event.get("service") == "light.turn_off"
        )
        countdown = [
            event["target"] for event in run.events[1:alert_start]
            if event.get("service") == "light.turn_on"
        ]
        self.assertEqual(list(dict.fromkeys(countdown)), expected)
        self.assertEqual(
            [event["target"] for event in run.events[alert_start:]
             if event.get("service") == "light.turn_off"],
            [entity for entity in expected for _ in range(2)] + expected,
        )

    def test_invalid_direction_stops_before_commands(self):
        run = TimerRun(inputs={"direction": "sideways"})
        with self.assertRaisesRegex(ScriptStopped, "Direction"):
            run.run()
        self.assertEqual(run.events, [])


if __name__ == "__main__":
    unittest.main()
