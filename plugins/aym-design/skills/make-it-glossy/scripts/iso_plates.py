#!/usr/bin/env python3
"""Draw a stack of isometric plates as an inline-ready SVG.

Each plate is a rounded diamond (the top face) sitting on its own extruded side wall,
lit from one side, with a soft blurred shadow on the floor under the stack. Colors come
only from theme variables (see make_theme.py), so the drawing follows the site's hue.
Each plate is a <g class="plate" style="--i:N"> so CSS can stagger an entrance, and the
script also writes label anchors as percentages of the drawing, for HTML labels.

Usage:
  iso_plates.py --layers 4 --out hero.svg --anchors hero-anchors.json --trace
  iso_plates.py --layers 3 --width 300 --gap 70 --light right --out -
"""
import argparse
import html
import json
import math
import re
import sys

ISO_RATIO = math.tan(math.radians(30))  # depth / width of a true isometric diamond
ID_PREFIX = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,40}\Z")

FALLBACK = {
    "plate-top": "#f4f6fa", "plate-edge": "#e3e8f0", "plate-side": "#c7d0dd",
    "plate-shade": "#a9b4c4", "surface": "#fbfcfe", "accent": "#5b74d6",
    "glow": "#b7c4f2", "line": "#dde3ec", "shadow-floor": "rgba(40,52,80,.28)",
}


def var(name, fallbacks=True):
    return f"var(--{name}, {FALLBACK[name]})" if fallbacks else f"var(--{name})"


def fmt(v):
    v = round(v, 2) + 0.0
    return f"{v:g}"


def diamond(w, d):
    return [(0.0, -d / 2), (w / 2, 0.0), (0.0, d / 2), (-w / 2, 0.0)]


def rounded_path(points, r):
    """Closed path through the points with each corner rounded by about r."""
    if r <= 0:
        return "M " + " L ".join(f"{fmt(x)} {fmt(y)}" for x, y in points) + " Z"
    n = len(points)
    cuts = []
    for i, (vx, vy) in enumerate(points):
        px, py = points[i - 1]
        nx, ny = points[(i + 1) % n]
        tp = min(r / math.hypot(px - vx, py - vy), 0.5)
        tn = min(r / math.hypot(nx - vx, ny - vy), 0.5)
        cuts.append(((vx + (px - vx) * tp, vy + (py - vy) * tp), (vx, vy),
                     (vx + (nx - vx) * tn, vy + (ny - vy) * tn)))
    parts = [f"M {fmt(cuts[0][2][0])} {fmt(cuts[0][2][1])}"]
    for i in list(range(1, n)) + [0]:
        a, v, b = cuts[i]
        parts.append(f"L {fmt(a[0])} {fmt(a[1])} Q {fmt(v[0])} {fmt(v[1])} {fmt(b[0])} {fmt(b[1])}")
    return " ".join(parts) + " Z"


def outline_points(points, r, steps=8):
    """Sample the rounded outline as points (used to build the side wall)."""
    if r <= 0:
        return list(points)
    n = len(points)
    out = []
    for i, (vx, vy) in enumerate(points):
        px, py = points[i - 1]
        nx, ny = points[(i + 1) % n]
        tp = min(r / math.hypot(px - vx, py - vy), 0.5)
        tn = min(r / math.hypot(nx - vx, ny - vy), 0.5)
        a = (vx + (px - vx) * tp, vy + (py - vy) * tp)
        b = (vx + (nx - vx) * tn, vy + (ny - vy) * tn)
        for k in range(steps + 1):
            t = k / steps
            out.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * vx + t * t * b[0],
                        (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * vy + t * t * b[1]))
    return out


def hull(points):
    """Convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set((round(x, 4), round(y, 4)) for x, y in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def polygon_path(points):
    return "M " + " L ".join(f"{fmt(x)} {fmt(y)}" for x, y in points) + " Z"


def scaled(points, k, dy=0.0):
    return [(x * k, y * k + dy) for x, y in points]


def build(layers=3, width=320, gap=None, thickness=None, radius=None, ratio=ISO_RATIO,
          light="left", pattern="grid", trace=False, id_prefix="iso", label=None, fallbacks=True):
    if layers < 1 or layers > 12:
        raise ValueError("layers must be between 1 and 12")
    if light not in ("left", "right"):
        raise ValueError("light must be left or right")
    if not width > 0 or not ratio > 0:
        raise ValueError("width and ratio must be greater than 0")
    for name, value in (("gap", gap), ("thickness", thickness), ("radius", radius)):
        if value is not None and not value >= 0:
            raise ValueError(f"{name} must be 0 or more")
    if not ID_PREFIX.match(id_prefix):
        raise ValueError("id must start with a letter and use only letters, digits, - and _")
    w = float(width)
    d = w * ratio
    gap = w * 0.2 if gap is None else float(gap)
    th = w * 0.07 if thickness is None else float(thickness)
    r = w * 0.055 if radius is None else float(radius)
    p = id_prefix
    label = label or f"Stack of {layers} layers"

    def v(name):
        return var(name, fallbacks)

    top_pts = diamond(w, d)
    top_path = rounded_path(top_pts, r)
    ring = outline_points(top_pts, r)
    wall_path = polygon_path(hull(ring + [(x, y + th) for x, y in ring]))
    inner_path = rounded_path(scaled(top_pts, 0.9), r * 0.9)

    blur = w * 0.04
    floor_dy = th + d * 0.12
    floor_path = rounded_path(scaled(top_pts, 1.08, floor_dy), r * 1.08)

    pad = blur * 3 + w * 0.05
    top_y = -(layers - 1) * gap - d / 2 - w * 0.05
    bottom_y = floor_dy + d * 0.54 + blur * 3
    vb = (-w / 2 - pad, top_y, w + 2 * pad, bottom_y - top_y)

    lit, dark = ("plate-side", "plate-shade") if light == "left" else ("plate-shade", "plate-side")

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="iso-plates rise-stack" viewBox="{" ".join(fmt(n) for n in vb)}" '
        f'role="img" aria-label="{html.escape(label, quote=True)}">',
        "<style>",
        f"svg.iso-plates .side {{ fill: url(#{p}-side); }}",
        f"svg.iso-plates .wall-edge {{ fill: none; stroke: {v('line')}; stroke-width: 1; }}",
        f"svg.iso-plates .top {{ fill: {v('plate-top')}; }}",
        f"svg.iso-plates .sheen {{ fill: url(#{p}-sheen); }}",
        f"svg.iso-plates .rim {{ fill: none; stroke: {v('plate-edge')}; stroke-width: 1.4; }}",
        f"svg.iso-plates .inner {{ fill: none; stroke: {v('surface')}; stroke-width: 1; opacity: 0.75; }}",
        f"svg.iso-plates .grid {{ fill: url(#{p}-grid); }}",
        f"svg.iso-plates .floor {{ fill: {v('shadow-floor')}; }}",
        f"svg.iso-plates .trace-bed {{ fill: none; stroke: {v('glow')}; stroke-width: 2.5; stroke-linecap: round; opacity: 0.55; }}",
        f"svg.iso-plates .trace {{ fill: none; stroke: {v('accent')}; stroke-width: 2.5; stroke-linecap: round; stroke-dasharray: 14 186; }}",
        "</style>",
        "<defs>",
        f'<linearGradient id="{p}-side" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" style="stop-color: {v(lit)}"/>'
        f'<stop offset="0.5" style="stop-color: {v(lit)}"/>'
        f'<stop offset="0.5" style="stop-color: {v(dark)}"/>'
        f'<stop offset="1" style="stop-color: {v(dark)}"/>'
        "</linearGradient>",
        f'<linearGradient id="{p}-sheen" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" style="stop-color: {v("surface")}" stop-opacity="0.9"/>'
        f'<stop offset="0.6" style="stop-color: {v("surface")}" stop-opacity="0"/>'
        "</linearGradient>",
        f'<filter id="{p}-blur" x="-50%" y="-50%" width="200%" height="200%">'
        f'<feGaussianBlur stdDeviation="{fmt(blur)}"/></filter>',
        f'<pattern id="{p}-grid" width="{fmt(w / 8)}" height="{fmt(d / 8)}" patternUnits="userSpaceOnUse" '
        f'x="{fmt(-w / 2)}" y="{fmt(-d / 2)}">'
        f'<path d="M 0 0 L {fmt(w / 8)} {fmt(d / 8)} M {fmt(w / 8)} 0 L 0 {fmt(d / 8)}" '
        f'style="fill: none; stroke: {v("plate-edge")}" stroke-width="0.8"/></pattern>',
        f'<clipPath id="{p}-clip"><path d="{top_path}"/></clipPath>',
        "</defs>",
        f'<path class="floor" d="{floor_path}" filter="url(#{p}-blur)"/>',
    ]

    anchors = []
    for i in range(layers):
        y = -(i * gap) + 0.0
        out.append(f'<g class="plate" style="--i:{i}" transform="translate(0 {fmt(y)})">')
        out.append(f'<path class="side" d="{wall_path}"/>')
        out.append(f'<path class="wall-edge" d="{wall_path}"/>')
        out.append(f'<path class="top" d="{top_path}"/>')
        if pattern == "grid" and i == layers - 1:
            out.append(f'<rect class="grid" x="{fmt(-w / 2)}" y="{fmt(-d / 2)}" width="{fmt(w)}" height="{fmt(d)}" '
                       f'clip-path="url(#{p}-clip)"/>')
        out.append(f'<path class="sheen" d="{top_path}"/>')
        out.append(f'<path class="rim" d="{top_path}"/>')
        out.append(f'<path class="inner" d="{inner_path}"/>')
        if trace and i == layers - 1:
            a = (-w / 4 * 0.8, -d / 4 * 0.8)
            b = (w / 4 * 0.8, -d / 4 * 0.8)
            c = (0.0, d / 2 * 0.7)
            tp = f"M {fmt(a[0])} {fmt(a[1])} L 0 0 L {fmt(b[0])} {fmt(b[1])} M 0 0 L {fmt(c[0])} {fmt(c[1])}"
            out.append(f'<path class="trace-bed" d="{tp}" pathLength="200"/>')
            out.append(f'<path class="trace" d="{tp}" pathLength="200"/>')
        out.append("</g>")
        ax, ay = w / 2, y
        anchors.append({"layer": i, "x": round((ax - vb[0]) / vb[2] * 100, 2),
                        "y": round((ay - vb[1]) / vb[3] * 100, 2), "side": "right"})
    out.append("</svg>")
    return {
        "svg": "\n".join(out) + "\n",
        "anchors": anchors,
        "geometry": {"width": w, "depth": round(d, 4), "gap": gap, "thickness": th, "radius": r,
                     "viewBox": [round(v, 2) for v in vb]},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw a stack of isometric plates as SVG.")
    ap.add_argument("--layers", type=int, default=3, help="1-12 plates")
    ap.add_argument("--width", type=float, default=320, help="plate width in SVG units")
    ap.add_argument("--gap", type=float, help="vertical distance between plates (default 0.2 x width)")
    ap.add_argument("--thickness", type=float, help="side wall height (default 0.07 x width)")
    ap.add_argument("--radius", type=float, help="corner rounding (default 0.055 x width; 0 = sharp)")
    ap.add_argument("--ratio", type=float, default=ISO_RATIO, help="depth / width (default true isometric 0.577)")
    ap.add_argument("--light", choices=("left", "right"), default="left")
    ap.add_argument("--pattern", choices=("grid", "none"), default="grid", help="pattern on the top plate")
    ap.add_argument("--trace", action="store_true", help="add a light line on the top plate")
    ap.add_argument("--id", dest="id_prefix", default="iso", help="prefix for ids when a page has several drawings")
    ap.add_argument("--label", help="what the stack shows, for screen readers (the aria-label)")
    ap.add_argument("--no-fallbacks", dest="fallbacks", action="store_false",
                    help="leave out the hex fallbacks (use when the SVG sits inline in a page with theme.css)")
    ap.add_argument("--out", required=True, help="SVG path, or - to print")
    ap.add_argument("--anchors", help="optional JSON path for label anchors")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    try:
        res = build(args.layers, args.width, args.gap, args.thickness, args.radius, args.ratio,
                    args.light, args.pattern, args.trace, args.id_prefix, args.label, args.fallbacks)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    try:
        if args.out == "-":
            sys.stdout.write(res["svg"])
        else:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(res["svg"])
        if args.anchors:
            with open(args.anchors, "w", encoding="utf-8") as fh:
                json.dump({"units": "x and y are percent of the drawing's width and height, from its top-left corner",
                           "order": "layer 0 is the bottom plate; each anchor is that plate's right corner",
                           "anchors": res["anchors"], "geometry": res["geometry"]}, fh, indent=2)
                fh.write("\n")
    except OSError as exc:
        print(f"could not write {exc.filename}: {exc.strerror} (does the folder exist?)", file=sys.stderr)
        return 2
    if args.out != "-":
        print(f"{args.layers} plate(s) written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
