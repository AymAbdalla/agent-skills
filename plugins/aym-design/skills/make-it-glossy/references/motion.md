# Motion: once, with a reason, and never forced

## The rules

1. Motion explains something: how the layers fit, where data flows, what changed. If it doesn't explain anything, cut it.
2. The entrance plays once, on first view. It doesn't replay on every scroll.
3. At most one endless loop on screen, and it pauses when scrolled out of view.
4. Everything is opt-in. Animations run only under `prefers-reduced-motion: no-preference`. A global rule turns everything off for visitors who ask for reduced motion, and scripts check the same setting before autoplay.
5. Animate `translate`, `opacity` and `scale` where you can, because browsers can move those without redrawing the page. The light line's dash position is the one exception: it's cheap for a thin line, but don't animate filters, blur or big shadows.

`assets/motion-base.css` implements rules 2 to 5. Copy it into the project and change the numbers, not the structure.

## Entrance: the stack settles into place

Each layer starts lower and transparent, then rises into place with a soft decelerating curve, a little after the layer below it. Higher layers travel further, so the stack seems to assemble.

- Plates: nothing to add. The `<svg>` from `iso_plates.py` already has `rise-stack`, and each plate has `--i`.
- HTML: add `class="rise"` and `style="--i: 0"`, then 1, 2 and so on, to the headline, subline and button.
- Tune `--rise-time`, `--rise-stagger`, `--rise-base` and `--rise-step` in `:root`.

The CSS animates the `translate` property, not `transform`. An SVG group already has a `transform="translate(...)"` attribute that places it in the stack, and a CSS `transform` animation would replace that attribute and drop every plate to the bottom. `translate` adds to it instead.

`animation-fill-mode: both` keeps each layer hidden until its delay ends, so nothing flashes into its final place first.

## Light line

The path has `pathLength="200"`, which tells the browser to treat its length as 200 whatever its real size. The dash pattern `14 186` adds up to 200, so moving the dash by 200 is exactly one lap, at any size. To change it, keep dash plus gap equal to 200.

- Speed: `--trace-time`. Add the class `is-active` to a parent to double the speed while something is being explained, such as during a step-through.
- Pause off-screen with this script:

```js
const loops = document.querySelectorAll('[data-loop]');
const io = new IntersectionObserver((entries) => {
  for (const e of entries) e.target.classList.toggle('is-offscreen', !e.isIntersecting);
});
loops.forEach((el) => io.observe(el));
```

Put `data-loop` on an element that contains the SVG, such as the graphic's wrapper. The pause rule matches `.is-offscreen .trace`, so it won't work on the SVG itself or on a sibling.

## The reduced-motion guard for scripts

CSS motion is covered by the media queries in `motion-base.css`. A script that starts motion by itself, such as an autoplaying step-through, a carousel or a counter that ticks up, has to check the same setting first:

```js
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
if (!still) startAutoplay();
```

At the calm level there's usually no such script, so only the off-screen pause is needed.

## Step-through explainer (demo level only)

A few steps, each highlighting one layer, with a caption and buttons. Autoplay is optional and never runs with reduced motion on. Keep the step number in one place and mark the active plate and label with `data-active`. CSS does all the visual work, so there's no animation library, and the same code works for any number of layers.

```html
<div class="hero-art" data-stage data-steps data-loop>
  <!-- the SVG from iso_plates.py, then one label per plate: -->
  <span class="pin" data-pin data-layer="0" style="left: …%; top: …%">Inbox</span>
  …
</div>
<p class="step-caption" aria-live="polite"></p>
<div class="step-controls">
  <button type="button" data-step-prev>Previous</button>
  <button type="button" data-step-play aria-pressed="false">Play</button>
  <button type="button" data-step-next>Next</button>
</div>
```

```js
const stage = document.querySelector('[data-steps]');
const plates = [...stage.querySelectorAll('.plate')];
const pins = [...stage.querySelectorAll('[data-pin]')];
const caption = document.querySelector('.step-caption');
const playButton = document.querySelector('[data-step-play]');
const captions = ['Tickets arrive in one inbox.', 'Each one gets tagged.', 'Rules pick a team.', 'It lands in that queue.'];
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let step = 0;
let timer = null;

function layerOf(el) { return Number(el.style.getPropertyValue('--i') || el.dataset.layer); }
function show(n) {
  step = (n + plates.length) % plates.length;
  for (const el of [...plates, ...pins]) el.toggleAttribute('data-active', layerOf(el) === step);
  stage.dataset.step = String(step);
  caption.textContent = captions[step];
}
function setPlaying(on) {
  clearInterval(timer);
  timer = on ? setInterval(() => show(step + 1), 2600) : null;
  playButton.setAttribute('aria-pressed', String(on));
  playButton.textContent = on ? 'Pause' : 'Play';
  stage.classList.toggle('is-active', on);
}
document.querySelector('[data-step-prev]').addEventListener('click', () => { setPlaying(false); show(step - 1); });
document.querySelector('[data-step-next]').addEventListener('click', () => { setPlaying(false); show(step + 1); });
playButton.addEventListener('click', () => setPlaying(!timer));
show(0);
setPlaying(!still);
```

```css
/* Dim the plate's parts, not the plate itself: the entrance animation holds
   each plate's own opacity at 1, so a rule on .plate would have no effect. */
[data-steps] .plate > * { transition: opacity 300ms ease; }
[data-steps][data-step] .plate:not([data-active]) > * { opacity: 0.4; }
[data-steps] .pin { transition: color 300ms ease, border-color 300ms ease; }
[data-steps] .pin[data-active] { color: var(--accent-strong); border-color: var(--accent); }
```

- Position each label with `left` and `top` from the anchors file, as in [depth](depth.md), and give it `data-layer` with its plate's number.
- Write one caption per layer, bottom to top. The caption sits in an `aria-live` region, so screen readers announce each step.
- Previous and Next stop autoplay, so a visitor who is reading isn't moved on. Play and Pause are one button with `aria-pressed`.
- `is-active` on the wrapper speeds up the light line while autoplay runs. Remove that line if one moving thing is enough.
- In React, keep `step` and `playing` in `useState`, run the timer in `useEffect` with a cleanup that clears it, and set `data-active` from state instead of `toggleAttribute`.

## Sections fading in on scroll

Where the browser supports scroll timelines, `.reveal` sections fade up as they enter, driven by scroll position instead of a timer. Where it doesn't, they simply show. That's fine, because nothing depends on it.

## Hover

`.lift` on a card raises it 3px and deepens its shadow on hover and on keyboard focus. Keep hover moves small, because big jumps feel cheap.

## Testing motion

- Turn on reduced motion in the operating system, or emulate it in the browser's developer tools, then reload. The page should look finished and nothing should move.
- `check_page.mjs` does both runs at every width. It fails if a CSS animation still runs with reduced motion on, if a script keeps changing the page with reduced motion on (autoplay without the guard), or if more than one endless loop runs with motion on. It can't see a canvas or video moving; check those by eye.
