# The look: color, type and space

## One hue, named roles

`make_theme.py` turns one hue into every color the page needs. It works in OKLCH, a color space where "lightness" means the same thing for every hue, so a green theme and a red theme come out equally light and calm. It writes plain hex values, with the OKLCH value beside each one as a comment.

| Role | Use it for |
| --- | --- |
| `--ink` | Headings and the biggest numbers |
| `--text` | Body text |
| `--muted` | Mono labels, captions, secondary text |
| `--line` | Hairline borders and dividers |
| `--accent` | Lines, glows, small marks and the light line. Don't put text on it (see buttons below) |
| `--accent-strong` | Accent-colored text and links, and solid button backgrounds with `--surface` text. Darkened to pass contrast, so both uses are covered |
| `--glow` | Soft accent behind the light line or a focus ring |
| `--surface` | The page background |
| `--surface-2`, `--surface-3` | Cards and bands. Any text role may sit on them |
| `--surface-4` | The deepest panels. Text on it is `--ink` or `--text` only: muted labels and accent text don't reach 4.5:1 there |
| `--plate-top`, `--plate-edge`, `--plate-side`, `--plate-shade` | The plate graphic's faces |
| `--shadow-rgb` | The shadow color, tinted with the hue. Used as `rgb(var(--shadow-rgb) / 0.12)` |
| `--shadow-soft`, `--shadow-lift`, `--shadow-floor` | Ready-made layered shadows |

Rules:
- Every color on the page comes from these variables. A hex value typed into a component is a bug, because it won't change when the hue does.
- Use the accent sparingly: one accent element per screen, and the rest stays ink, text and muted.
- The theme script guarantees 4.5:1 or better for `--ink` and `--text` on all four surfaces, and for `--muted` and `--accent-strong` on `--surface` to `--surface-3`. The report lists every pair.
- Solid buttons use `background: var(--accent-strong); color: var(--surface)`. The theme script guarantees that pair at 4.5:1 or better. Dark text on `--accent` might pass for one hue and fail for the next.
- Other hues are only for meaning, such as red for an error.
- To change the color, re-run the script. Don't edit the hex values.
- In a Tailwind project, keep `theme.css` and point the config's colors at the variables, for example `colors: { ink: 'var(--ink)', muted: 'var(--muted)', accent: 'var(--accent)', surface: 'var(--surface)' }`, so classes like `text-ink` follow the hue too.
- `--chroma` sets how colorful the theme is: 0.08 is quiet, 0.14 is the default, and 0.2 or more is bold. Bright hues such as yellow and cyan get darkened automatically where text needs contrast, and the report lists every change it made.

## Shadows that feel like light, not smudges

Layer two shadows: a tight, faint one for the edge and a wide, soft one for the lift. Tint both with the hue. Grey shadows on a tinted page look dirty, while tinted ones look like real light bouncing off a colored surface.

```css
.card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-l);
  box-shadow: var(--shadow-soft);
}
```

Keep shadow opacity low (0.06 to 0.24). If a shadow is the first thing you notice, it's too strong.

## Type

- **Display headings:** the variable font at `--weight-display` (660), tracking `--track-display` (-0.042em), line height about 1.02. Big sizes need tighter tracking than body text. As a rule of thumb, the bigger the size, the more negative the letter-spacing.
- **Fit the headline to its size:** `--step-5` suits about 6 words or fewer. For longer headlines use `--step-4`. At 1440px wide, the headline should take no more than 4 lines and leave the main button visible without scrolling. If it doesn't, shorten the headline or drop a step.
- **Section headings:** `--weight-head` (590), tracking `--track-head`, line height about 1.12.
- **Body:** `--weight-body` (420), normal tracking, line height 1.55 to 1.65, and lines no longer than about 68 characters (`max-width: 68ch`).
- **Mono labels** (the small line above a heading, a tag, a label on the graphic): `--font-mono`, uppercase, `--step--1`, tracking `--track-label`, color `--muted` or `--accent-strong`.

```css
.label {
  font: 500 var(--step--1) / 1.2 var(--font-mono);
  letter-spacing: var(--track-label);
  text-transform: uppercase;
  color: var(--muted);
}
h1 {
  font: var(--weight-display) var(--step-5) / 1.02 var(--font-sans);
  letter-spacing: var(--track-display);
  color: var(--ink);
  text-wrap: balance;
}
```

In-between weights only work with a variable font. Good choices that are free to use are Inter, Geist, Manrope and Plus Jakarta Sans for the sans, and JetBrains Mono, Geist Mono and IBM Plex Mono for labels. Self-host them so the page doesn't wait on another server. Pick a pairing per project instead of reusing the studied site's pair every time.

## Size and space

- The theme's `--step--1` to `--step-5` sizes use `clamp()`, so text grows smoothly with the window instead of jumping at breakpoints.
- Content sits in `width: var(--wrap)`, which is 88% of the window up to 1180px. Center it with `margin-inline: auto`.
- Sections are separated by `--space-section`, which is large on purpose. Empty space is what makes a page read as calm and expensive.
- The hero is the exception: give it `--space-7` above and below, not `--space-section`. At 1440×900 the headline, the main button and the whole graphic (with its caption and buttons at the demo level) should fit without scrolling.
- Inside a section, use the `--space-*` steps. Pick from the scale. Don't invent one-off values.
- Radii: `--radius-s` for chips, `--radius-m` for inputs and small cards, `--radius-l` for large panels. Use the same radius for the same kind of thing everywhere.

## Buttons and cards

```css
.btn {
  display: inline-flex; align-items: center; gap: var(--space-2);
  padding: 0.8em 1.3em; border: 0; border-radius: 999px;
  background: var(--accent-strong); color: var(--surface);
  font: var(--weight-head) var(--step-0) / 1 var(--font-sans);
  box-shadow: var(--shadow-soft);
}
.btn.quiet { background: var(--surface-2); color: var(--ink); }
.card {
  padding: var(--space-6); border: 1px solid var(--line); border-radius: var(--radius-l);
  background: var(--surface-2); box-shadow: var(--shadow-soft);
}
```

Every name here is one that `make_theme.py` writes.

## Restraint checklist

- One hue, two fonts and about four text sizes per screen.
- One accent element per view.
- One hero graphic per page, and one light line in it.
- If a new element doesn't explain anything, leave it out.
