"""Rules for aym-design make-it-glossy: the one-hue theme maker and the isometric plate drawer."""
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/aym-design/skills/make-it-glossy"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


theme = load("make_theme")
plates = load("iso_plates")

TEXT_ROLES = ("ink", "text", "muted", "accent-strong")
HUES = (0, 30, 60, 100, 150, 200, 250, 300)
HEX = re.compile(r"^#[0-9a-f]{6}$")


def run(mod, argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = mod.main(argv)
    return code, out.getvalue() + err.getvalue()


class ThemeTests(unittest.TestCase):
    def test_every_role_is_a_valid_hex_color(self):
        t = theme.build_theme(250)
        for role in theme.ROLES:
            self.assertIn(role, t["colors"], role)
            self.assertRegex(t["colors"][role]["hex"], HEX, role)

    def test_text_roles_pass_contrast_on_every_surface_text_may_sit_on(self):
        # Bands use --surface-3, so muted labels and accent text must pass there too;
        # --surface-4 is for panels whose text is ink or text only (look.md).
        allowed = {"ink": ("surface", "surface-2", "surface-3", "surface-4"),
                   "text": ("surface", "surface-2", "surface-3", "surface-4"),
                   "muted": ("surface", "surface-2", "surface-3"),
                   "accent-strong": ("surface", "surface-2", "surface-3")}
        for chroma in (0.08, 0.14, 0.2, 0.3):
            for hue in range(0, 360, 15):
                t = theme.build_theme(hue, chroma)
                for role, backgrounds in allowed.items():
                    for bg in backgrounds:
                        ratio = theme.contrast(t["colors"][role]["hex"], t["colors"][bg]["hex"])
                        self.assertGreaterEqual(ratio, 4.5, f"hue {hue} chroma {chroma}: {role} on {bg} = {ratio:.2f}")
                        self.assertIn(f"{role} on {bg}", t["contrast"], "the report lists every pair it checked")

    def test_muted_stays_lighter_than_body_text(self):
        for hue in HUES:
            c = theme.build_theme(hue)["colors"]
            self.assertGreater(c["muted"]["l"], c["text"]["l"], f"hue {hue}: muted must still read as secondary")

    def test_same_hue_gives_identical_output(self):
        self.assertEqual(theme.render_css(theme.build_theme(150)), theme.render_css(theme.build_theme(150)))

    def test_changing_the_hue_changes_every_tinted_color(self):
        a, b = theme.build_theme(150), theme.build_theme(20)
        for role in ("accent", "surface-2", "plate-side", "ink"):
            self.assertNotEqual(a["colors"][role]["hex"], b["colors"][role]["hex"], role)

    def test_all_colors_stay_inside_the_screen_gamut(self):
        for hue in HUES:
            for role, c in theme.build_theme(hue, chroma=0.3)["colors"].items():
                r, g, b = theme.linear_rgb(c["l"], c["c"], c["h"])
                for v in (r, g, b):
                    self.assertGreaterEqual(v, -1e-6, f"hue {hue} {role}")
                    self.assertLessEqual(v, 1 + 1e-6, f"hue {hue} {role}")

    def test_lightness_fixes_are_reported(self):
        t = theme.build_theme(100, chroma=0.2)
        fixed = [a for a in t["adjustments"] if a["kind"] == "darkened for contrast"]
        self.assertTrue(fixed, "a bright yellow accent should need darkening to read as text")
        self.assertLess(t["colors"]["accent-strong"]["l"], t["colors"]["accent"]["l"])

    def test_shadow_color_is_tinted_with_the_hue(self):
        t = theme.build_theme(250)
        r, g, b = (int(x) for x in t["shadow_rgb"].split())
        self.assertGreater(b, r, "a blue hue should give a blue-tinted shadow")
        self.assertIn("--shadow-rgb:", theme.render_css(t))

    def test_css_names_every_role_and_the_hue(self):
        css = theme.render_css(theme.build_theme(150))
        self.assertIn("--hue: 150;", css)
        for role in theme.ROLES:
            self.assertIn(f"--{role}:", css)

    def test_hue_out_of_range_is_refused(self):
        code, out = run(theme, ["--hue", "400", "--out", "-"])
        self.assertEqual(code, 2)
        self.assertIn("hue", out)

    def test_cli_writes_css_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            css, rep = Path(d, "theme.css"), Path(d, "theme-report.json")
            code, out = run(theme, ["--hue", "150", "--out", str(css), "--report", str(rep)])
            self.assertEqual(code, 0, out)
            self.assertIn("--accent:", css.read_text())
            data = json.loads(rep.read_text())
            self.assertEqual(data["hue"], 150)
            self.assertTrue(data["passed"])


def parse(svg_text):
    return ET.fromstring(svg_text)


NS = {"s": "http://www.w3.org/2000/svg"}


class PlateTests(unittest.TestCase):
    def test_svg_is_valid_and_has_one_group_per_layer(self):
        out = plates.build(layers=4)
        root = parse(out["svg"])
        groups = root.findall(".//s:g[@class='plate']", NS)
        self.assertEqual(len(groups), 4)

    def test_layers_sit_at_fixed_offsets_and_carry_a_stagger_index(self):
        out = plates.build(layers=3, gap=40)
        root = parse(out["svg"])
        groups = root.findall(".//s:g[@class='plate']", NS)
        for i, g in enumerate(groups):
            self.assertIn(f"--i:{i}", g.get("style").replace(" ", ""))
            y = float(re.search(r"translate\(0[ ,]+(-?[\d.]+)\)", g.get("transform")).group(1))
            self.assertAlmostEqual(y, -i * 40, places=3)

    def test_colors_come_only_from_theme_variables(self):
        svg = plates.build(layers=3)["svg"]
        for value in re.findall(r"(?:fill|stroke|stop-color|flood-color)\s*:\s*([^;\"]+)", svg):
            value = value.strip()
            self.assertTrue(value.startswith("var(--") or value in ("none", "transparent", "url(#") or value.startswith("url(#"),
                            f"hard-coded color: {value}")

    def test_true_isometric_ratio_by_default(self):
        out = plates.build(layers=1, width=200, radius=0)
        self.assertAlmostEqual(out["geometry"]["depth"] / 200, 0.5774, places=3)

    def test_radius_zero_gives_sharp_corners(self):
        svg = plates.build(layers=1, radius=0)["svg"]
        top = re.search(r'class="top"[^>]*d="([^"]+)"', svg) or re.search(r'd="([^"]+)"[^>]*class="top"', svg)
        self.assertNotIn("Q", top.group(1))

    def test_anchors_are_percentages_inside_the_drawing(self):
        out = plates.build(layers=5)
        self.assertEqual(len(out["anchors"]), 5)
        for a in out["anchors"]:
            self.assertTrue(0 <= a["x"] <= 100 and 0 <= a["y"] <= 100, a)

    def test_ids_are_prefixed_so_two_drawings_can_share_a_page(self):
        svg = plates.build(layers=2, id_prefix="hero")["svg"]
        for ident in re.findall(r'id="([^"]+)"', svg):
            self.assertTrue(ident.startswith("hero-"), ident)

    def test_trace_path_is_optional(self):
        self.assertNotIn('class="trace"', plates.build(layers=3)["svg"])
        self.assertIn('class="trace"', plates.build(layers=3, trace=True)["svg"])

    def test_light_side_flips_the_side_gradient(self):
        left = plates.build(layers=1, light="left")["svg"]
        right = plates.build(layers=1, light="right")["svg"]
        self.assertNotEqual(left, right)

    def test_viewbox_holds_every_layer(self):
        out = plates.build(layers=6, gap=50)
        x, y, w, h = (float(v) for v in parse(out["svg"]).get("viewBox").split())
        self.assertLessEqual(y, -5 * 50 - out["geometry"]["depth"] / 2)
        self.assertGreaterEqual(y + h, out["geometry"]["depth"] / 2 + out["geometry"]["thickness"])

    def test_bad_layer_count_is_refused(self):
        code, out = run(plates, ["--layers", "0", "--out", "-"])
        self.assertEqual(code, 2)
        self.assertIn("layers", out)

    def test_sizes_that_cannot_draw_are_refused_with_a_message(self):
        for args in (["--width", "0"], ["--width", "-10"], ["--gap", "-1"], ["--thickness", "-1"],
                     ["--radius", "-1"], ["--ratio", "0"], ["--id", "bad id\""]):
            code, out = run(plates, ["--layers", "3", "--out", "-", *args])
            self.assertEqual(code, 2, f"{args}: {out}")
            self.assertNotIn("Traceback", out)

    def test_a_missing_output_folder_gives_a_message_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            missing = str(Path(d, "no-such-folder", "out"))
            for mod, argv in ((plates, ["--layers", "2", "--out", missing + ".svg"]),
                              (theme, ["--hue", "150", "--out", missing + ".css"])):
                code, out = run(mod, argv)
                self.assertEqual(code, 2, out)
                self.assertIn("no-such-folder", out)

    def test_label_and_entrance_class_are_set(self):
        svg = plates.build(layers=3, label="Three layers: data, rules, forecast")["svg"]
        root = parse(svg)
        self.assertEqual(root.get("aria-label"), "Three layers: data, rules, forecast")
        self.assertIn("rise-stack", root.get("class").split())

    def test_no_fallbacks_leaves_only_theme_variables(self):
        svg = plates.build(layers=2, fallbacks=False)["svg"]
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{6}", svg), "inline drawings should carry no hex colors")
        self.assertIn("var(--plate-top)", svg)

    def test_anchors_say_their_units_and_order(self):
        with tempfile.TemporaryDirectory() as d:
            anchors = Path(d, "anchors.json")
            run(plates, ["--layers", "2", "--out", str(Path(d, "x.svg")), "--anchors", str(anchors)])
            data = json.loads(anchors.read_text())
            self.assertIn("percent", data["units"])
            self.assertIn("bottom", data["order"])

    def test_cli_writes_svg_and_anchors(self):
        with tempfile.TemporaryDirectory() as d:
            svg, anchors = Path(d, "hero.svg"), Path(d, "anchors.json")
            code, out = run(plates, ["--layers", "3", "--out", str(svg), "--anchors", str(anchors), "--trace"])
            self.assertEqual(code, 0, out)
            parse(svg.read_text())
            self.assertEqual(len(json.loads(anchors.read_text())["anchors"]), 3)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class CheckPageArgumentTests(unittest.TestCase):
    """Bad options must stop the browser check before it runs, never quietly turn a check off."""

    def run_check(self, *args):
        with tempfile.TemporaryDirectory() as d:
            page = Path(d, "page.html")
            page.write_text("<!doctype html><title>x</title>")
            proc = subprocess.run(["node", str(SKILL / "scripts/check_page.mjs"), str(page), "--out", str(Path(d, "out")), *args],
                                  capture_output=True, text=True, timeout=60)
            return proc.returncode, proc.stdout + proc.stderr

    def test_a_loop_limit_that_is_not_a_whole_number_is_refused(self):
        for value in ("abc", "1.5", "-1"):
            code, out = self.run_check("--max-loops", value)
            self.assertEqual(code, 2, f"--max-loops {value}: {out}")
            self.assertIn("--max-loops", out)

    def test_a_bad_watch_time_is_refused(self):
        code, out = self.run_check("--watch", "-5")
        self.assertEqual(code, 2, out)
        self.assertIn("--watch", out)


# 30 dots moved by a script on every frame, with no reduced-motion guard.
MANY_MOVERS = """<!doctype html><title>movers</title>
<div id="field"></div>
<script>
  const field = document.getElementById('field');
  const dots = Array.from({ length: 30 }, () => field.appendChild(document.createElement('i')));
  (function step(t) {
    dots.forEach((d, i) => { d.style.transform = `translateX(${Math.round(Math.sin(t / 300 + i) * 20)}px)`; });
    requestAnimationFrame(step);
  })(0);
</script>"""

# 600 elements changed once, a second after load, then never again.
ONE_BURST = """<!doctype html><title>burst</title>
<div id="field"></div>
<script>
  const field = document.getElementById('field');
  const items = Array.from({ length: 600 }, () => field.appendChild(document.createElement('i')));
  addEventListener('load', () => setTimeout(() => items.forEach((el) => el.setAttribute('data-ready', '1')), 1000));
</script>"""

# 600 elements changed once, then one element that keeps changing, with no reduced-motion guard.
BURST_THEN_FLAG = """<!doctype html><title>burst then flag</title>
<div id="field"></div><div id="flag"></div>
<script>
  const field = document.getElementById('field');
  const items = Array.from({ length: 600 }, () => field.appendChild(document.createElement('i')));
  addEventListener('load', () => setTimeout(() => {
    items.forEach((el) => el.setAttribute('data-ready', '1'));
    let n = 0;
    setInterval(() => document.getElementById('flag').setAttribute('data-n', ++n), 700);
  }, 400));
</script>"""

# One text change, a second after load, then nothing else.
ONE_TEXT_CHANGE = """<!doctype html><title>one text change</title>
<p id="status">Loading</p>
<script>
  addEventListener('load', () => setTimeout(() => { document.getElementById('status').firstChild.data = 'Ready'; }, 1000));
</script>"""


@unittest.skipUnless(shutil.which("node") and os.environ.get("PLAYWRIGHT_FROM"),
                     "needs node and PLAYWRIGHT_FROM pointing at a project with the playwright package")
class CheckPageScriptMotionTests(unittest.TestCase):
    """With reduced motion on, a script that keeps changing the page must fail, however many elements it moves."""

    def run_check(self, html, engine="chromium"):
        with tempfile.TemporaryDirectory() as d:
            page, out = Path(d, "page.html"), Path(d, "out")
            page.write_text(html)
            proc = subprocess.run(["node", str(SKILL / "scripts/check_page.mjs"), str(page), "--out", str(out),
                                   "--engines", engine, "--widths", "390", "--wait", "500"],
                                  capture_output=True, text=True, timeout=120, cwd=d)
            text = proc.stdout + proc.stderr
            if proc.returncode == 3:
                self.skipTest(f"browser check unavailable: {text.strip()}")
            runs = {r["motion"]: r for r in json.loads((out / "results.json").read_text())["runs"]}
            return proc.returncode, text, runs

    def test_many_elements_changing_every_frame_fail_the_still_run(self):
        code, out, runs = self.run_check(MANY_MOVERS)
        self.assertEqual(code, 1, out)
        self.assertFalse(runs["reduce"]["passed"], out)
        self.assertIn("a script keeps changing the page", out)
        self.assertGreater(runs["reduce"]["script_changes"]["attribute_changes"], 500, out)
        self.assertTrue(runs["no-preference"]["passed"], out)

    def test_one_burst_of_many_changes_still_passes(self):
        code, out, runs = self.run_check(ONE_BURST)
        self.assertEqual(code, 0, out)
        self.assertTrue(runs["reduce"]["passed"], out)

    def test_the_failure_names_the_element_that_keeps_changing_first(self):
        code, out, runs = self.run_check(BURST_THEN_FLAG)
        self.assertEqual(code, 1, out)
        self.assertFalse(runs["reduce"]["passed"], out)
        self.assertIn("e.g. div#flag [data-n]", out)

    def test_one_text_change_is_counted_once_and_gives_no_warning_in_webkit(self):
        # Taking the screenshot changes the page in WebKit; those changes must not be counted.
        code, out, runs = self.run_check(ONE_TEXT_CHANGE, engine="webkit")
        self.assertEqual(code, 0, out)
        self.assertTrue(runs["reduce"]["passed"], out)
        self.assertEqual(runs["reduce"]["script_changes"], {"attribute_changes": 0, "text_changes": 1}, out)
        self.assertNotIn("text keeps changing", out)


if __name__ == "__main__":
    unittest.main()
