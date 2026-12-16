# Checks: what proves what

## The browser check

`node <skill-dir>/scripts/check_page.mjs <url-or-file> --out <scratch>/glossy-check`

For each engine it can start (Chromium, and WebKit, the engine behind Safari), at widths 360, 390, 768, 1024 and 1440, once with motion and once with reduced motion, it:

| Check | Fails when |
| --- | --- |
| Sideways scroll | The page is wider than the window by more than 1px |
| Errors | A script throws, a request fails, or a response is 400 or higher |
| Still means still | Any animation is running with reduced motion on, or a script keeps changing the page's attributes or classes in two or more separate seconds (autoplay, a carousel). It watches for 4 s after the wait (change it with `--watch`; 0 turns it off), so a script that repeats every 3 s or faster is caught. Text that keeps changing, such as a clock, gives a warning instead |
| Loop budget | More than one endless animation is running with motion on (change it with `--max-loops`). Loops are counted by animation name, so many elements sharing one loop count once. Scroll-driven animations such as `.reveal` aren't counted. |
| Pinned labels | An element with `data-pin` sits outside its `data-stage` wrapper |

It saves a screenshot of every run plus `results.json`. It warns, but doesn't fail, when an entrance is still running after the wait (2.5 s by default; change it with `--wait`). Scroll-driven animations are left out of that warning, because they follow the scroll and never finish on their own. Exit codes: 0 passed, 1 a check failed, 2 bad arguments, 3 nothing could run.

It needs the `playwright` package. It looks in the current folder's `node_modules`, or in a project named with `PLAYWRIGHT_FROM=/path/to/project/package.json` (the project's folder works too). An engine that won't start is listed as unavailable, never as passed. Installing Playwright or its browsers is a download, so ask the user first.

## When the browser check can't run

Use whatever browser you can drive. At each of the five widths, take a screenshot and run:

```js
document.documentElement.scrollWidth - window.innerWidth   // must be 0 or 1
document.getAnimations().filter(a => a.playState === 'running').length   // 0 with reduced motion
```

With reduced motion on, also watch the page for about 5 seconds: nothing should move or change by itself.

Report the engine check as unavailable and say which of these you did instead.

## One review pass, then stop

Look at the screenshots yourself and answer each question once:

1. Does every color come from the theme? Search the page and its CSS for `#` hex values outside `theme.css`. With `--no-fallbacks`, the plate SVG adds none.
2. Is there one accent element per view, not five?
3. Does the hero graphic show the user's real layers, with the right labels, readable at 360px?
4. Does the headline read in one glance? Is the main button visible without scrolling at 1440 and at 390?
5. Does the entrance explain the stack, and is it done within about 1.5 s?
6. With reduced motion on, does the page look finished?
7. Did the theme report pass, with the lowest text contrast at 4.5:1 or better? Is all text on `--surface-4` in `--ink` or `--text`? Do the buttons use `--accent-strong` with `--surface` text?

Fix what fails and run the check again. After that second run, stop and list anything still open in the report. More rounds of polish cost time and rarely change what a visitor notices.

## What these checks don't prove

- That the page looks premium. That's a judgment, so show the person the screenshots.
- Widths between the five tested ones. Resize slowly through the range once by hand if the layout is unusual.
- Contrast of text on photos, gradients or the accent color. Check those pairs separately.
- Behavior on a real phone: touch, slow networks, older browsers. Test there before launch.
- Frame rate. On a slow laptop, watch the entrance once. If it stutters, reduce the layer count or remove the blur.
- Motion a script draws without changing the page's markup, such as a canvas or a video, and script changes that repeat more slowly than every 3 s. Check those by eye with reduced motion on.
- The light line's pause. It runs as long as the page is open, and only the visitor's reduced-motion setting stops it. WCAG 2.2.2 (Pause, Stop, Hide) asks for a way to pause moving content that lasts more than 5 seconds beside other content. If the line carries meaning, stop it after a few laps (`animation-iteration-count`) or add a pause button.
