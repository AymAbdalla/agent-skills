#!/usr/bin/env python3
"""Make a whole site theme from one hue.

Every color is a named role (ink, text, accent, surfaces, plate faces, shadow) made in
the OKLCH color space from one hue and one colorfulness value. Text roles are darkened
until they pass WCAG AA contrast (4.5:1) on every surface they may sit on (TEXT_PAIRS:
ink and text on all four surfaces; muted and accent-strong on the first three), and any color the screen
cannot show is pulled back inside the sRGB gamut. Change the hue by re-running this
script, never by editing the colors by hand.

Usage:
  make_theme.py --hue 150 --out theme.css --report theme-report.json
  make_theme.py --hue 20 --chroma 0.18 --out -      (print the CSS)
"""
import argparse
import json
import math
import sys

# role: (lightness 0-1, share of the chosen chroma)
SPEC = {
    "ink": (0.22, 0.35),
    "text": (0.40, 0.25),
    "muted": (0.52, 0.20),
    "line": (0.90, 0.12),
    "accent": (0.60, 1.00),
    "accent-strong": (0.60, 1.00),
    "glow": (0.80, 0.80),
    "surface": (0.985, 0.04),
    "surface-2": (0.955, 0.12),
    "surface-3": (0.92, 0.20),
    "surface-4": (0.86, 0.30),
    "plate-top": (0.975, 0.10),
    "plate-edge": (0.93, 0.15),
    "plate-side": (0.82, 0.40),
    "plate-shade": (0.70, 0.50),
}
ROLES = tuple(SPEC)
# Each text role and the surfaces it may sit on. Bands use --surface-3, so muted labels
# and accent text are checked there too. --surface-4 is for panels whose text is ink or
# text only: a muted label dark enough for it would look the same as body text.
TEXT_PAIRS = {
    "ink": ("surface", "surface-2", "surface-3", "surface-4"),
    "text": ("surface", "surface-2", "surface-3", "surface-4"),
    "muted": ("surface", "surface-2", "surface-3"),
    "accent-strong": ("surface", "surface-2", "surface-3"),
}
TEXT_ROLES = tuple(TEXT_PAIRS)
MIN_CONTRAST = 4.5
SHADOW = (0.38, 0.60)

FONT_SANS = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
FONT_MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace'


def linear_rgb(l, c, h):
    """OKLCH to linear-light sRGB (values outside 0-1 are outside the screen gamut)."""
    a = c * math.cos(math.radians(h))
    b = c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def in_gamut(l, c, h):
    return all(-1e-7 <= v <= 1 + 1e-7 for v in linear_rgb(l, c, h))


def fit_chroma(l, c, h):
    """Largest chroma at or below c that the screen can show at this lightness and hue."""
    if in_gamut(l, c, h):
        return c
    lo, hi = 0.0, c
    for _ in range(40):
        mid = (lo + hi) / 2
        if in_gamut(l, mid, h):
            lo = mid
        else:
            hi = mid
    return lo


def encode(v):
    v = min(1.0, max(0.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def to_rgb255(l, c, h):
    return tuple(int(round(encode(v) * 255)) for v in linear_rgb(l, c, h))


def to_hex(l, c, h):
    return "#" + "".join(f"{v:02x}" for v in to_rgb255(l, c, h))


def luminance(hex_color):
    def lin(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(fg, bg):
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def make_color(l, share, hue, chroma, role, adjustments):
    wanted = chroma * share
    c = fit_chroma(l, wanted, hue)
    if wanted - c > 0.005:
        adjustments.append({"role": role, "kind": "chroma reduced to fit the screen",
                            "from": round(wanted, 4), "to": round(c, 4)})
    c = math.floor(c * 10000) / 10000  # round down so the stored value stays inside the gamut
    return {"l": round(l, 4), "c": c, "h": hue, "hex": to_hex(l, c, hue)}


def build_theme(hue, chroma=0.14):
    adjustments = []
    colors = {role: make_color(l, share, hue, chroma, role, adjustments) for role, (l, share) in SPEC.items()}

    for role, backgrounds in TEXT_PAIRS.items():
        l, share = SPEC[role]
        start = l
        while l > 0.05 and any(contrast(colors[role]["hex"], colors[bg]["hex"]) < MIN_CONTRAST
                               for bg in backgrounds):
            l = round(l - 0.01, 4)
            colors[role] = make_color(l, share, hue, chroma, role, [])
        if l < start:
            adjustments.append({"role": role, "kind": "darkened for contrast", "from": start, "to": l})

    pairs = {f"{role} on {bg}": round(contrast(colors[role]["hex"], colors[bg]["hex"]), 2)
             for role, backgrounds in TEXT_PAIRS.items() for bg in backgrounds}
    sl, sshare = SHADOW
    shadow = to_rgb255(sl, fit_chroma(sl, chroma * sshare, hue), hue)
    return {
        "hue": hue,
        "chroma": chroma,
        "colors": colors,
        "shadow_rgb": " ".join(str(v) for v in shadow),
        "contrast": pairs,
        "adjustments": adjustments,
        "passed": all(v >= MIN_CONTRAST for v in pairs.values()),
    }


def render_css(t, font_sans=FONT_SANS, font_mono=FONT_MONO):
    lines = [
        "/* Theme made by make_theme.py from one hue. To change the color, re-run the script",
        "   with a new --hue; don't edit the colors by hand. Fonts, sizes and spacing are",
        "   ordinary values you may edit. */",
        ":root {",
        f"  --hue: {t['hue']};",
    ]
    for role, c in t["colors"].items():
        lines.append(f"  --{role}: {c['hex']}; /* oklch({c['l']} {c['c']} {c['h']}) */")
    lines += [
        f"  --shadow-rgb: {t['shadow_rgb']};",
        "  --shadow-soft: 0 1px 2px rgb(var(--shadow-rgb) / 0.06), 0 10px 28px -6px rgb(var(--shadow-rgb) / 0.10);",
        "  --shadow-lift: 0 2px 6px rgb(var(--shadow-rgb) / 0.08), 0 22px 54px -14px rgb(var(--shadow-rgb) / 0.24);",
        "  --shadow-floor: rgb(var(--shadow-rgb) / 0.28);",
        "",
        f"  --font-sans: {font_sans};",
        f"  --font-mono: {font_mono};",
        "  --weight-body: 420;",
        "  --weight-head: 590;",
        "  --weight-display: 660;",
        "  --track-display: -0.042em;",
        "  --track-head: -0.025em;",
        "  --track-label: 0.14em;",
        "",
        "  --step--1: clamp(0.78rem, 0.75rem + 0.12vw, 0.85rem);",
        "  --step-0: clamp(1rem, 0.96rem + 0.2vw, 1.12rem);",
        "  --step-1: clamp(1.2rem, 1.1rem + 0.45vw, 1.45rem);",
        "  --step-2: clamp(1.5rem, 1.28rem + 0.95vw, 2.05rem);",
        "  --step-3: clamp(1.9rem, 1.5rem + 1.8vw, 2.9rem);",
        "  --step-4: clamp(2.4rem, 1.7rem + 3.1vw, 4.2rem);",
        "  --step-5: clamp(2.9rem, 1.8rem + 4.9vw, 5.8rem);",
        "",
        "  --space-1: 0.25rem;",
        "  --space-2: 0.5rem;",
        "  --space-3: 0.75rem;",
        "  --space-4: 1rem;",
        "  --space-5: 1.5rem;",
        "  --space-6: 2.25rem;",
        "  --space-7: 3.5rem;",
        "  --space-section: clamp(4.5rem, 3rem + 6vw, 9rem);",
        "  --wrap: min(88%, 1180px);",
        "  --radius-s: 8px;",
        "  --radius-m: 14px;",
        "  --radius-l: 22px;",
        "  --ease-out-soft: cubic-bezier(0.2, 0.75, 0.25, 1);",
        "}",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make a site theme from one hue.")
    parser.add_argument("--hue", type=float, required=True, help="0-360, the color family")
    parser.add_argument("--chroma", type=float, default=0.14, help="0.02-0.37, how colorful (default 0.14)")
    parser.add_argument("--font-sans", default=FONT_SANS)
    parser.add_argument("--font-mono", default=FONT_MONO)
    parser.add_argument("--out", required=True, help="theme.css path, or - to print")
    parser.add_argument("--report", help="optional JSON report path")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)

    if not 0 <= args.hue <= 360:
        print(f"hue must be between 0 and 360, got {args.hue:g}", file=sys.stderr)
        return 2
    if not 0.02 <= args.chroma <= 0.37:
        print(f"chroma must be between 0.02 and 0.37, got {args.chroma:g}", file=sys.stderr)
        return 2

    hue = int(args.hue) if float(args.hue).is_integer() else round(args.hue, 2)
    t = build_theme(hue % 360 if hue == 360 else hue, args.chroma)
    css = render_css(t, args.font_sans, args.font_mono)
    try:
        if args.out == "-":
            sys.stdout.write(css)
        else:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(css)
        if args.report:
            with open(args.report, "w", encoding="utf-8") as fh:
                json.dump(t, fh, indent=2)
                fh.write("\n")
    except OSError as exc:
        print(f"could not write {exc.filename}: {exc.strerror} (does the folder exist?)", file=sys.stderr)
        return 2

    worst = min(t["contrast"].items(), key=lambda kv: kv[1])
    summary = (f"hue {t['hue']}: {'passed' if t['passed'] else 'FAILED'}; lowest text contrast "
               f"{worst[1]}:1 ({worst[0]}); {len(t['adjustments'])} adjustment(s)")
    print(summary, file=sys.stderr if args.out == "-" else sys.stdout)
    return 0 if t["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
