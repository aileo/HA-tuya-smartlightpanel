"""Offline tests of the standalone panel script blueprints."""

import unittest

from test_timer_blueprint import TimerRun, ScriptStopped, load_blueprint


class EffectsBlueprintTests(unittest.TestCase):
    def run_blueprint(self, name, panels=3, inputs=None, fields=None):
        run = TimerRun(
            panels=panels, inputs=inputs, fields=fields,
            blueprint=load_blueprint(name),
        )
        run.run()
        return run

    def test_shutdown_order_and_pacing(self):
        for direction in ("ascending", "descending"):
            with self.subTest(direction=direction):
                run = self.run_blueprint(
                    "panel_shutdown", inputs={"direction": direction, "interval": 1.5}
                )
                expected = run.entities if direction == "ascending" else run.entities[::-1]
                self.assertEqual(
                    [event["target"] for event in run.events if "service" in event],
                    expected,
                )
                self.assertEqual(
                    [event["delay"] for event in run.events if "delay" in event],
                    [1.5, 1.5],
                )
        run = self.run_blueprint("panel_shutdown", panels=1)
        self.assertEqual(len(run.events), 1)

    def test_wave_styles_and_bounce(self):
        for style in ("moving", "cumulative"):
            for panels in (1, 3):
                for direction in ("ascending", "descending"):
                    for bounce in (False, True):
                        with self.subTest(style=style, panels=panels,
                                          direction=direction, bounce=bounce):
                            run = self.run_blueprint("panel_color_wave", panels, {
                                "wave_style": style, "direction": direction,
                                "bounce": bounce, "passes": 3, "interval": 1,
                            })
                            order = run.entities if direction == "ascending" else run.entities[::-1]
                            expected = order + (order[::-1] if bounce else order) + order
                            self.assertEqual(
                                [e["target"] for e in run.events
                                 if e.get("service") == "light.turn_on"], expected
                            )
                            off = [e["target"] for e in run.events
                                   if e.get("service") == "light.turn_off"]
                            self.assertEqual(
                                off, order + expected if style == "moving" else []
                            )
                            self.assertEqual(
                                len([e for e in run.events if "delay" in e]), panels * 3
                            )

    def test_progress_boundaries_fractional_and_override(self):
        cases = [
            (0, "ascending", [0, 0, 0, 0]),
            (100, "ascending", [200, 200, 200, 200]),
            (37.5, "ascending", [200, 100, 0, 0]),
            (37.5, "descending", [200, 100, 0, 0]),
            (0.01, "ascending", [0, 0, 0, 0]),
        ]
        for percent, direction, expected in cases:
            with self.subTest(percent=percent, direction=direction):
                run = self.run_blueprint("panel_progress", 4, {
                    "brightness": 200, "direction": direction, "default_progress": 90
                }, {"progress_percent": percent})
                order = run.entities if direction == "ascending" else run.entities[::-1]
                self.assertEqual([e["target"] for e in run.events], order)
                self.assertEqual([
                    e["data"].get("brightness", 0) for e in run.events
                ], expected)
                self.assertTrue(all(
                    e["service"] == ("light.turn_on" if brightness else "light.turn_off")
                    for e, brightness in zip(run.events, expected)
                ))
        run = self.run_blueprint("panel_progress", 2, {"default_progress": 50})
        self.assertEqual([e["service"] for e in run.events], ["light.turn_on", "light.turn_off"])

    def test_alternating_uses_indices_not_sorted_position(self):
        run = TimerRun(panels=3, blueprint=load_blueprint("panel_alternating_colors"))
        run.entities = ["light.zebra", "light.alpha", "light.other"]
        run.indices = dict(zip(run.entities, (1, 4, 5)))
        run.device_entities = list(reversed(run.entities))
        run.run()
        self.assertEqual([e["target"] for e in run.events], run.entities)
        self.assertEqual([e["data"]["rgb_color"] for e in run.events], [
            [255, 0, 0], [0, 0, 255], [255, 0, 0]
        ])

    def test_invalid_metadata_and_unavailable_stop_before_commands(self):
        names = ("panel_shutdown", "panel_color_wave", "panel_progress",
                 "panel_alternating_colors")
        for name in names:
            for problem in ("empty", "missing", "invalid", "duplicate", "unavailable"):
                with self.subTest(name=name, problem=problem):
                    run = TimerRun(blueprint=load_blueprint(name))
                    if problem == "empty":
                        run.device_entities = []
                    elif problem == "missing":
                        run.indices[run.entities[0]] = None
                    elif problem == "invalid":
                        run.indices[run.entities[0]] = 13
                    elif problem == "duplicate":
                        run.indices[run.entities[0]] = 2
                    else:
                        run.unavailable.add(run.entities[0])
                    with self.assertRaises(ScriptStopped):
                        run.run()
                    self.assertEqual(run.events, [])

    def test_invalid_settings_and_service_errors_are_visible(self):
        cases = [
            ("panel_shutdown", {"interval": 0}, {}),
            ("panel_color_wave", {"passes": 1.5}, {}),
            ("panel_color_wave", {"wave_style": "bad"}, {}),
            ("panel_color_wave", {"wave_style": "moving", "color": [0, 0, 256]}, {}),
            ("panel_progress", {"color": None}, {}),
            ("panel_alternating_colors", {"brightness": 0}, {}),
            ("panel_alternating_colors", {"even_color": [0, "red", 0]}, {}),
        ]
        for name, inputs, fields in cases:
            with self.subTest(name=name, inputs=inputs, fields=fields):
                run = TimerRun(inputs=inputs, fields=fields, blueprint=load_blueprint(name))
                with self.assertRaises(ScriptStopped):
                    run.run()
                self.assertEqual(run.events, [])
        run = TimerRun(blueprint=load_blueprint("panel_shutdown"))
        run.fail_off = run.entities[1]
        with self.assertRaisesRegex(RuntimeError, "Could not send panel command"):
            run.run()
        self.assertEqual([e["target"] for e in run.events if "service" in e],
                         [run.entities[0]])

    def test_all_call_fields_override_configured_values(self):
        cases = [
            ("panel_timer", {"default_duration": 1, "flash_count": 1},
             {"direction": "descending", "duration_minutes": 2,
              "flash_count": 2, "flash_interval": 1},
             {"direction": "descending", "total_duration": 2,
              "blink_count": 2, "phase_duration": 1}),
            ("panel_shutdown", {},
             {"direction": "descending", "interval": 1},
             {"direction": "descending", "interval": 1}),
            ("panel_color_wave", {"bounce": True},
             {"direction": "descending", "wave_style": "moving", "bounce": False,
              "color": [0, 100, 200], "brightness": 70, "interval": 1,
              "passes": 2},
             {"direction": "descending", "wave_style": "moving", "bounce": False,
              "color": [0, 100, 200], "brightness": 70, "interval": 1, "passes": 2}),
            ("panel_progress", {},
             {"direction": "descending", "progress_percent": 0,
              "color": [0, 100, 200], "brightness": 70},
             {"direction": "descending", "progress": 0,
              "color": [0, 100, 200], "brightness": 70}),
            ("panel_alternating_colors", {},
             {"odd_color": [0, 100, 200], "even_color": [0, 200, 100],
              "brightness": 70},
             {"odd_color": [0, 100, 200], "even_color": [0, 200, 100],
              "brightness": 70}),
        ]
        for name, inputs, fields, expected in cases:
            with self.subTest(name=name):
                run = self.run_blueprint(name, inputs=inputs, fields=fields)
                for key, value in expected.items():
                    self.assertEqual(run.context[key], value)
                self.assertEqual(run.warnings, [])
                if name == "panel_progress":
                    self.assertTrue(all(e["service"] == "light.turn_off" for e in run.events))
                if name == "panel_color_wave":
                    on = [e for e in run.events if e.get("service") == "light.turn_on"]
                    self.assertEqual([e["target"] for e in on], run.entities[::-1] * 2)
                    self.assertTrue(all(e["data"] == {
                        "rgb_color": [0, 100, 200], "brightness": 70
                    } for e in on))

    def test_invalid_overrides_warn_and_use_defaults(self):
        cases = [
            ("panel_timer", {"default_duration": 1},
             {"direction": "bad", "duration_minutes": 0, "flash_count": 0,
              "flash_interval": None},
             {"direction": "ascending", "total_duration": 1,
              "blink_count": 5, "phase_duration": 2}),
            ("panel_shutdown", {}, {"direction": "bad", "interval": 0},
             {"direction": "ascending", "interval": 2}),
            ("panel_color_wave", {},
             {"direction": "bad", "wave_style": "bad", "bounce": "no",
              "color": [0, 0, 256], "brightness": 0, "interval": 0, "passes": 0},
             {"direction": "ascending", "wave_style": "cumulative", "bounce": False,
              "color": [255, 0, 0], "brightness": 255, "interval": 2, "passes": 1}),
            ("panel_progress", {},
             {"direction": "bad", "progress_percent": float("nan"),
              "color": None, "brightness": 0},
             {"direction": "ascending", "progress": 50,
              "color": [0, 255, 0], "brightness": 255}),
            ("panel_alternating_colors", {},
             {"odd_color": [], "even_color": [0, "red", 0], "brightness": 0},
             {"odd_color": [255, 0, 0], "even_color": [0, 0, 255],
              "brightness": 255}),
        ]
        for name, inputs, fields, expected in cases:
            with self.subTest(name=name):
                run = self.run_blueprint(name, inputs=inputs, fields=fields)
                for key, value in expected.items():
                    self.assertEqual(run.context[key], value)
                self.assertEqual(len(run.warnings), len(fields))
                for field in fields:
                    self.assertTrue(any(field in w["message"] for w in run.warnings))
                self.assertTrue(all(w["level"] == "warning" for w in run.warnings))

    def test_invalid_fallback_and_device_stop_before_panel_commands(self):
        cases = [
            ("panel_timer", {"default_duration": 0}, {"duration_minutes": -1}),
            ("panel_shutdown", {"interval": 0}, {"interval": -1}),
            ("panel_color_wave", {"bounce": "invalid"}, {"bounce": "invalid"}),
            ("panel_progress", {"default_progress": -1}, {"progress_percent": -1}),
            ("panel_alternating_colors", {"odd_color": []}, {"odd_color": []}),
        ]
        names = [name for name, _, _ in cases]
        for name, inputs, fields in cases:
            with self.subTest(name=name):
                run = TimerRun(inputs=inputs, fields=fields, blueprint=load_blueprint(name))
                with self.assertRaises(ScriptStopped):
                    run.run()
                self.assertEqual(run.events, [])
                self.assertEqual(len(run.warnings), 1)
        for name in names:
            for value in (None, "", "wrong-device"):
                with self.subTest(name=name, device=value):
                    run = TimerRun(fields={"target_device": value}, blueprint=load_blueprint(name))
                    with self.assertRaises(ScriptStopped):
                        run.run()
                    self.assertEqual(run.events, [])
                    self.assertEqual(run.warnings, [])

    def test_device_override_targets_only_other_device(self):
        names = ("panel_timer", "panel_shutdown", "panel_color_wave",
                 "panel_progress", "panel_alternating_colors")
        for name in names:
            with self.subTest(name=name):
                run = TimerRun(
                    panels=2, inputs={"default_duration": 1, "flash_count": 1},
                    fields={"target_device": "other-device"}, blueprint=load_blueprint(name),
                )
                other = ["light.other_1", "light.other_2"]
                run.indices.update(dict(zip(other, (1, 2))))
                run.context["device_entities"] = lambda device: {
                    "test-device": run.entities, "other-device": other
                }.get(device, [])
                run.run()
                for event in run.events:
                    if "target" in event:
                        target = event["target"]
                        self.assertTrue(
                            all(entity in other for entity in target)
                            if isinstance(target, list) else target in other
                        )


if __name__ == "__main__":
    unittest.main()
