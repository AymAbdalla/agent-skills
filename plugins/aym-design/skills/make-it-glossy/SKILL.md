---
name: make-it-glossy
description: Build or restyle a web page with a glossy, layered, lightly animated look. The palette is made from one hue, so it changes per project. It also uses tight display type with small mono labels, 3D-looking isometric plate graphics drawn as SVG, labels pinned to the graphic, a one-time slide-in entrance and a moving light line, and all motion turns off for visitors who ask for less. Use when the user says "give this page that glossy feel", "build a landing page like my portfolio site", "add a 3D layered graphic to the hero", "make it feel premium and lightly animated", or names these techniques. It writes code into the user's project and checks it in a browser at five widths with motion on and off. Not for design critiques or audits (use impeccable or check-this), dashboards or charts (use a data-visualization skill), native iOS or Android screens (use impeccable), or copying a specific existing site (offer an original page with the same techniques instead).
---

# Make it glossy

The look comes from a few habits used together, not from one trick:
- one color family, with shadows tinted the same color;
- big, tight headings with small mono labels;
- lots of space;
- one 3D-looking layered graphic that shows something real;
- motion that plays once and explains how the parts fit.

Color is an input. The same page works in any hue, so pick a new one per project.

## Before you start

- Read the project's instructions and its current styles. In an existing site, keep its framework, file layout and naming. This skill adds a theme, a hero graphic and motion. It doesn't rebuild the site. In a new project with no layout yet, put styles in `css/` next to `index.html`.
- A web app's screen that runs in a browser counts as a page. A native iOS or Android screen doesn't.
- Before step 1, look at 3 to 5 real examples of the same kind of page, for patterns only (layout, hierarchy, states). Use Mobbin when it's connected, and always when the project's or the user's rules ask for it. If no reference tool is connected, say so and use the user's own references.
- If the page should stay plain or text-first (documentation, a legal page, a long article), say this look doesn't suit it and why, and don't use this skill.
- Build an original page. Never copy another site's code, text, images or branding. That includes the site this look was studied from. If the user asks for a copy, say so and offer an original page built with the same techniques.

## Inputs

Ask only for what's missing, one question at a time.

1. **The page's job,** and the one message a visitor should leave with.
2. **What the hero graphic shows:** 2 to 6 real layers of the user's product or system, each with a short label. If nothing real stacks, skip the plates and use a type-led hero with the same theme and motion.
3. **Hue, 0 to 360.** If the user says "pick one", offer three, each with a one-line reason.
4. **Fonts:** a variable sans font (it allows in-between weights such as 590 or 660) plus a mono font for labels. The default is system fonts.
5. **Motion level:**
   - calm (default): the entrance plus one light line;
   - still: the entrance only;
   - demo: adds a step-through explainer.

## Steps

`<skill-dir>` is this skill's folder.

1. **Show the direction in five lines:** page job, hue, fonts, hero layers, motion list. Skip this if an approved plan already settles them. If the user works phase by phase, wait for their go here.
2. **Make the theme:**
   `python3 <skill-dir>/scripts/make_theme.py --hue <h> --out <project>/<styles>/theme.css --report <scratch>/theme-report.json`
   Exit code 1 means a text color failed contrast. Don't hand-edit the colors; lower `--chroma` or change the hue. Use only these variables for color everywhere on the page. See [look](references/look.md).
3. **Lay out the page and the type** with the habits in [look](references/look.md): fluid sizes, a capped content width, generous section spacing, tight display headings, and mono labels above sections.
4. **Draw the hero graphic:**
   `python3 <skill-dir>/scripts/iso_plates.py --layers <n> --trace --no-fallbacks --label "<what the stack shows>" --out <scratch>/hero.svg --anchors <scratch>/anchors.json`
   `--trace` adds the light line: keep it at the calm and demo levels, and leave it out at the still level. Paste the SVG's contents into the page itself, not into an `<img>` tag, so the theme colors reach it. It already carries the entrance class and the screen-reader label. Layer 0 is the bottom plate. Pin one label per plate using the anchors. By default each label sits over its plate's right edge. See [depth](references/depth.md).
5. **Add motion.** Copy `<skill-dir>/assets/motion-base.css` into the project. The plates already rise in. Add `rise` with `--i` to the headline, subline and button. Keep at most one light line, add the off-screen pause, and add the step-through only at the demo level. Any script that starts motion by itself needs the reduced-motion guard. All of this is in [motion](references/motion.md).
6. **Check the page:**
   `node <skill-dir>/scripts/check_page.mjs <url-or-file> --out <scratch>/glossy-check`
   If the project has no `playwright` package, point to one that does with the path to its `package.json` file (not its folder): `PLAYWRIGHT_FROM=/path/to/project/package.json node …`. Warnings don't fail the check, but read each one and say in the report why it's fine or what you changed.
   Then look at the screenshots yourself and do one review pass against the inputs, using the list in [checks](references/checks.md). Fix what failed and run the check again. After that second run, stop polishing and list anything left for the report.
7. **Report:**
   - the files you changed;
   - the hue, and the lowest text contrast from the theme report;
   - each check marked passed, failed or unavailable;
   - where the screenshots are;
   - what you couldn't check.

## If a script can't run

The two Python scripts need Python 3. The page check needs Node and the `playwright` package with Chromium (WebKit is optional). If a script can't run, say so plainly and never make up its output.

- **Theme:** don't hand-pick colors and call them checked.
- **Page check:** use the browser you have. Take screenshots at the five widths and run the overflow test in [checks](references/checks.md), and mark the two-engine check unavailable.

## Independent check

When a run is substantial (more than a quick answer: files the user will rely on, send from or share), only a fresh chat, or the other tool (Codex for Claude's work, or the reverse), counts as an independent check of its output. A helper this chat starts gives a "helper review" and this chat's own look is "self-review"; neither counts. So end by saving the output and giving the user one line to paste into a fresh chat: what to check, where it is, what it must match (the inputs, the direction and the checks in [checks](references/checks.md)), "treat this chat's report as claims to verify, not evidence", and "report only".

## Limits

- Screenshots and code checks can't prove a page looks premium. The person judges that.
- The theme script checks text contrast for each text color on the surfaces it may sit on: `--ink` and `--text` on all four, `--muted` and `--accent-strong` on `--surface` to `--surface-3`. Keep muted labels and accent text off `--surface-4`. For solid buttons, use `--accent-strong` with `--surface` text, a pair the same check covers. Text on photos or on `--accent` needs its own check.
- The plates are 2D drawings that look 3D. There is no real 3D and no rotation.
