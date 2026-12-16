# Depth: isometric plates and pinned labels

## What the plate graphic is

Isometric drawing shows a 3D object with no vanishing point. Lines that are parallel stay parallel, and a square floor tile becomes a diamond about 0.58 times as tall as it is wide. That's the "true isometric" ratio, tan 30°. This makes a stack of flat plates look solid without any 3D software.

`iso_plates.py` draws each plate from the same diamond, in layers from back to front:

1. **Floor shadow:** a slightly bigger diamond under the whole stack, blurred and filled with the tinted shadow color. It makes the stack sit on the page instead of floating.
2. **Side wall:** the diamond extended downward by the plate's thickness. A gradient splits it at the front corner, so one side is lit (`--plate-side`) and the other is in shade (`--plate-shade`). That split is what sells the 3D.
3. **Top face:** the diamond itself, in `--plate-top`.
4. **Grid** (top plate only): a fine diamond grid in `--plate-edge`, clipped to the top face. It adds texture and shows the angle.
5. **Sheen:** a fade from the page color to clear across the top face, like light catching a glossy surface.
6. **Rim and inner line:** a thin edge line plus a slightly smaller lighter outline inside it, so the edge reads as a bevel.
7. **Light line** (with `--trace`): a short path on the top plate. The motion CSS sends a dash along it.

All the colors are theme variables, with neutral fallbacks so the SVG file still looks right when opened on its own.

## Script options

| Option | Default | What it changes |
| --- | --- | --- |
| `--layers` | 3 | Number of plates, 1 to 12. Use 2 to 6 on a page. |
| `--width` | 320 | Plate width in drawing units. The SVG scales to its container, so this only sets the proportions of the other defaults. |
| `--gap` | 0.2 × width | Space between plates. Bigger gaps feel airy, and smaller ones look like a solid block. |
| `--thickness` | 0.07 × width | Side wall height |
| `--radius` | 0.055 × width | Corner rounding. 0 gives sharp corners. |
| `--ratio` | 0.577 | Depth ÷ width. 0.5 is the flatter look common in pixel art. |
| `--light` | left | Which side is lit |
| `--pattern` | grid | Grid on the top plate, or `none` |
| `--trace` | off | Adds the light line |
| `--id` | iso | Prefix for the gradient and filter ids. Give each drawing its own prefix when a page has more than one. |
| `--label` | "Stack of N layers" | The screen-reader description (the `aria-label`). Always set it to what the stack shows. |
| `--no-fallbacks` | off | Leaves out the hex fallback colors. Use it when the SVG sits inline in a page that loads `theme.css`, so the page holds no stray hex values. Leave fallbacks on for a standalone `.svg` file. |
| `--anchors` | — | Writes label positions. `x` and `y` are percent of the drawing's width and height, measured from its top-left corner. Layer 0 is the bottom plate. |

Each plate is `<g class="plate" style="--i:N">`, with N counting from 0 at the bottom. The `<svg>` already carries the class `rise-stack`, so `motion-base.css` staggers the plates in with no extra markup.

## Choosing the layers

The plates should show something true about the product, such as "data in → scoring → actions" or "sources → model → interface". Two to six layers, each with a label of one to three words. If the product doesn't have layers, don't force a stack. Use a type-led hero instead.

## Pinned labels

The labels are real HTML text, so they stay readable, selectable and translatable. They're positioned over the SVG and sized in container query units (`cqw`, a percentage of the graphic's width), so they keep their place and proportion as the graphic scales.

```html
<figure class="stage" data-stage>
  <!-- inline SVG from iso_plates.py, with class="iso-plates rise-stack" -->
  <span class="pin" data-pin="scoring" style="left: 91.6%; top: 49.3%">Scoring</span>
</figure>
```

```css
.stage {
  position: relative;
  width: min(100%, 560px);
  container-type: inline-size;
}
.stage svg { display: block; width: 100%; height: auto; }
.pin {
  position: absolute;
  translate: calc(-100% - 0.5em) -50%;   /* end just left of the anchor point */
  font: 500 clamp(10px, 2.3cqw, 13px) / 1 var(--font-mono);
  letter-spacing: var(--track-label);
  text-transform: uppercase;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0.45em 0.8em;
  box-shadow: var(--shadow-soft);
  white-space: nowrap;
}
```

- Take `left` and `top` from the anchors file. Each anchor is a plate's right corner, and the label ends just inside it, over the plate's right edge. Nudge it if a label covers the light line.
- Keep `data-stage` on the wrapper and `data-pin` on each label. `check_page.mjs` uses them to fail any label that slips outside the graphic.
- To put labels outside the plates on the right, give the stage room first (for example `padding-inline-end: 22cqw` on a wrapper that is the `data-stage`), then use `translate: 0.5em -50%`. Without that room they run past the edge, and the check fails them. Below about 420px of graphic width, a list under the graphic often reads better than pins.
- The `clamp()` keeps labels at 10px or larger on small screens.

## Accessibility

The SVG carries `role="img"` and an `aria-label`. Set it with `--label` to say what the stack shows, such as "Three layers: data sources, scoring, daily actions". Because the labels are real text, screen readers read them too.
