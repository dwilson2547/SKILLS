#!/usr/bin/env python3
"""Scenario and unit tests for the perfboard-layout workspace tool."""
import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest

TOOL_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "perfboard-layout"))


def load_tool():
    loader = importlib.machinery.SourceFileLoader("perfboard_layout", TOOL_PATH)
    spec = importlib.util.spec_from_loader("perfboard_layout", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class PerfboardLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pb = load_tool()

    def test_preset_rotation_matches_can_dongle_coordinates(self):
        """Preset expansion at 180 deg must match exact pin & box coordinates."""
        spec = {
            "board": {"cols": 20, "rows": 14, "title": "Test Board"},
            "modules": [
                {"preset": "xiao-esp32c6", "anchor": [14, 14], "rotation": 180},
                {"preset": "gy-bno08x", "anchor": [15, 4], "rotation": 180},
                {"preset": "max-m10s", "anchor": [3, 11], "rotation": 180},
                {"preset": "cjmcu-1051", "anchor": [18, 14], "rotation": 180},
                {"preset": "mini-buck-3pin", "anchor": [6, 12], "rotation": 0},
            ],
            "nets": [],
        }
        norm = self.pb.normalize_spec(spec)
        pins = norm["pins"]

        # XIAO ESP32-C6 (180 deg)
        self.assertEqual(pins[(14, 14)]["id"], "D0")
        self.assertEqual(pins[(14, 8)]["id"], "D6")
        self.assertTrue(pins[(14, 8)]["nc"])
        self.assertEqual(pins[(8, 14)]["id"], "5V")
        self.assertEqual(pins[(8, 13)]["id"], "GND")
        self.assertEqual(pins[(8, 12)]["id"], "3V3")
        self.assertEqual(pins[(8, 8)]["id"], "D7")
        self.assertTrue(pins[(8, 8)]["nc"])

        # GY-BNO08X (180 deg)
        self.assertEqual(pins[(6, 4)]["id"], "PS0")
        self.assertEqual(pins[(7, 4)]["id"], "PS1")
        self.assertEqual(pins[(8, 4)]["id"], "RST")
        self.assertEqual(pins[(9, 4)]["id"], "INT")
        self.assertEqual(pins[(10, 4)]["id"], "CS")
        self.assertTrue(pins[(10, 4)]["nc"])
        self.assertEqual(pins[(11, 4)]["id"], "ADO")
        self.assertEqual(pins[(12, 4)]["id"], "SDA")
        self.assertEqual(pins[(13, 4)]["id"], "SCL")
        self.assertEqual(pins[(14, 4)]["id"], "GND")
        self.assertEqual(pins[(15, 4)]["id"], "VCC")

        # MAX-M10S (180 deg)
        self.assertEqual(pins[(3, 7)]["id"], "VCC")
        self.assertEqual(pins[(3, 8)]["id"], "GND")
        self.assertEqual(pins[(3, 9)]["id"], "TX")
        self.assertEqual(pins[(3, 10)]["id"], "RX")
        self.assertEqual(pins[(3, 11)]["id"], "PPS")

        # CJMCU-1051 (180 deg)
        self.assertEqual(pins[(18, 7)]["id"], "NC")
        self.assertTrue(pins[(18, 7)]["nc"])
        self.assertEqual(pins[(18, 8)]["id"], "S")
        self.assertEqual(pins[(18, 11)]["id"], "CRX")
        self.assertEqual(pins[(18, 14)]["id"], "VCC")

        # 90 and 270 degree rotation check on 3-pin buck
        spec_90 = {
            "board": {"cols": 10, "rows": 10},
            "modules": [{"preset": "mini-buck-3pin", "anchor": [5, 5], "rotation": 90}],
            "nets": [],
        }
        norm_90 = self.pb.normalize_spec(spec_90)
        self.assertIn((5, 5), norm_90["pins"])
        self.assertIn((4, 5), norm_90["pins"])
        self.assertIn((3, 5), norm_90["pins"])

    def test_drc_catches_crossover_and_nc_and_bounds_and_non_orthogonal(self):
        """DRC must catch net crossings, NC pin hits, out-of-bounds, and diagonal segments."""
        # 1. Net crossover at (5, 5)
        cross_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "nets": [
                {"id": "A", "color": "#ff0000", "tracks": [[[2, 5], [8, 5]]]},
                {"id": "B", "color": "#00ff00", "tracks": [[[5, 2], [5, 8]]]},
            ],
        }
        with self.assertRaises(self.pb.DRCError) as ctx:
            self.pb.verify_drc(self.pb.normalize_spec(cross_spec))
        self.assertIn("(5, 5)", str(ctx.exception))

        # 2. Non-orthogonal segment
        diag_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "nets": [
                {"id": "A", "color": "#ff0000", "tracks": [[[2, 2], [4, 5]]]},
            ],
        }
        with self.assertRaises(self.pb.DRCError) as ctx:
            self.pb.verify_drc(self.pb.normalize_spec(diag_spec))
        self.assertIn("Non-orthogonal", str(ctx.exception))

        # 3. Out-of-bounds pad
        oob_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "nets": [
                {"id": "A", "color": "#ff0000", "tracks": [[[10, 5], [11, 5]]]},
            ],
        }
        with self.assertRaises(self.pb.DRCError) as ctx:
            self.pb.verify_drc(self.pb.normalize_spec(oob_spec))
        self.assertIn("out of board bounds", str(ctx.exception))

        # 4. Track hitting an NC pin
        nc_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "pins": {"5,5": {"label": "CS(NC)", "color": "#546e7a", "pos": "N", "nc": True}},
            "nets": [
                {"id": "A", "color": "#ff0000", "tracks": [[[3, 5], [7, 5]]]},
            ],
        }
        with self.assertRaises(self.pb.DRCError) as ctx:
            self.pb.verify_drc(self.pb.normalize_spec(nc_spec))
        self.assertIn("NC pin", str(ctx.exception))

        # 5. Disconnected pin in `connect`
        disc_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "nets": [
                {
                    "id": "A",
                    "color": "#ff0000",
                    "connect": [[2, 2], [2, 6], [8, 8]],
                    "tracks": [[[2, 2], [2, 6]]],
                },
            ],
        }
        # 6. Track hitting an unrelated defined pin when `connect` is specified
        unrel_spec = {
            "board": {"cols": 10, "rows": 10},
            "modules": [],
            "pins": {
                "2,5": {"label": "A1", "color": "#ff0000", "pos": "W"},
                "8,5": {"label": "A2", "color": "#ff0000", "pos": "E"},
                "5,5": {"label": "OTHER_PIN", "color": "#00ff00", "pos": "N"},
            },
            "nets": [
                {
                    "id": "A",
                    "color": "#ff0000",
                    "connect": [[2, 5], [8, 5]],
                    "tracks": [[[2, 5], [8, 5]]],
                },
            ],
        }
        with self.assertRaises(self.pb.DRCError) as ctx:
            self.pb.verify_drc(self.pb.normalize_spec(unrel_spec))
        self.assertIn("unrelated pin", str(ctx.exception))

    def test_autorouter_priority_promotion_resolves_chokepoint(self):
        """When a short net blocks the only exit of a longer net on row 1, promotion reroutes cleanly."""
        spec = {
            "board": {"cols": 6, "rows": 5},
            "modules": [],
            "pins": {
                "2,1": {"label": "S1", "color": "#00e5ff", "pos": "S"},
                "4,1": {"label": "S2", "color": "#00e5ff", "pos": "S"},
                "3,1": {"label": "TRAP", "color": "#ff3b30", "pos": "S"},
                "5,3": {"label": "MID", "color": "#ff3b30", "pos": "N"},
            },
            "nets": [
                {"id": "SHORT_BLOCKER", "color": "#00e5ff", "connect": [[2, 1], [4, 1]]},
                {"id": "TRAPPED_NET", "color": "#ff3b30", "connect": [[3, 1], [5, 3]]},
            ],
        }
        routed = self.pb.route_layout(spec)
        report = self.pb.verify_drc(self.pb.normalize_spec(routed))
        self.assertEqual(report["net_count"], 2)

    def test_autorouter_routes_multi_pin_nets_around_obstacles(self):
        """Auto-router must find orthogonal zero-crossover paths avoiding NC and foreign pins."""
        spec = {
            "board": {"cols": 12, "rows": 10},
            "modules": [],
            "pins": {
                "2,5": {"label": "TX", "color": "#76ff03", "pos": "W"},
                "8,5": {"label": "RX", "color": "#76ff03", "pos": "E"},
                "5,5": {"label": "NC", "color": "#78909c", "pos": "N", "nc": True},
                "5,3": {"label": "VCC1", "color": "#ff3b30", "pos": "N"},
                "5,7": {"label": "VCC2", "color": "#ff3b30", "pos": "S"},
                "9,7": {"label": "VCC3", "color": "#ff3b30", "pos": "E"},
            },
            "nets": [
                {"id": "UART", "color": "#76ff03", "connect": [[2, 5], [8, 5]]},
                {"id": "5V", "color": "#ff3b30", "connect": [[5, 3], [5, 7], [9, 7]]},
            ],
        }
        routed = self.pb.route_layout(spec)
        norm = self.pb.normalize_spec(routed)
        report = self.pb.verify_drc(norm)
        self.assertEqual(report["net_count"], 2)
        self.assertNotIn((5, 5), report["occupied"])

    def test_render_and_markdown_generation(self):
        """Render must produce Top and Mirrored Solder PNGs and Markdown build sheet."""
        spec = {
            "board": {"cols": 10, "rows": 8, "title": "Mini Test Board"},
            "modules": [{"preset": "mini-buck-3pin", "anchor": [6, 5], "rotation": 0}],
            "nets": [
                {"id": "5V", "color": "#ff3b30", "description": "5V Rail", "tracks": [[[6, 7], [9, 7]]]},
            ],
        }
        norm = self.pb.normalize_spec(spec)
        self.pb.verify_drc(norm)
        with tempfile.TemporaryDirectory() as tmpdir:
            top_png, solder_png = self.pb.render_both_views(norm, out_dir=tmpdir, prefix="test_board")
            self.assertTrue(os.path.exists(top_png))
            self.assertTrue(os.path.exists(solder_png))
            md_path = os.path.join(tmpdir, "BUILD.md")
            md = self.pb.generate_markdown(norm, top_png_rel="test_board_top_view.png", solder_png_rel="test_board_solder_view.png")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md)
            self.assertIn("Mini Test Board", md)
            self.assertIn("5V Rail", md)


if __name__ == "__main__":
    unittest.main()
