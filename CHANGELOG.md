# Changelog

## 0.8.0 (2026-12-16)

A new plugin, aym-design, with one skill, make-it-glossy. It ships in the agent-skills copy beside aym-skills, aym-story and aym-lab, and all four move to 0.8.0 together (aym-lab's library gains nine entries). aym-gtm moves to 0.7.0 on its own line and ships in gtm-engine with a connected demo of all ten GTM skills and the fixes it found; gtm-engine's changelog has the details.

### New

- **aym-design: make-it-glossy.** Builds or restyles a web page with a glossy, layered, lightly animated look. `make_theme.py` makes every color from one hue in OKLCH and refuses a theme whose text fails 4.5:1 on the surfaces text may sit on. `iso_plates.py` draws a stack of isometric plates as inline SVG with label anchors. `motion-base.css` gives a one-time entrance, at most one light line that pauses off-screen, and a global off switch for reduced motion. `check_page.mjs` checks the page in Chromium and WebKit at five widths with motion on and off: sideways scroll, errors, motion that keeps running under reduced motion (CSS animations and script changes), the loop budget and labels that leave the graphic. `tests/test_design_make_it_glossy.py` covers the scripts; its four browser tests run only when `PLAYWRIGHT_FROM` points at a project with the `playwright` package.

### Library

- The study of the portfolio site's visual design (`library/dissections/aymabdalla-site-visual-design/dissection.md`) adds nine proposed mechanics, all review pending: a single-hue palette with tinted shadows, tight display type with mono labels, labels locked to an illustration, an isometric SVG plate stack, a one-shot staggered entrance, a dash-offset flow trace, CSS playback driven by a state class, motion that is opt-in with a global off switch, and an overflow check across widths.

## 0.7.0 (2026-12-03)

Three small changes drawn from a study of AWS's AI-DLC workflows, so a fresh Check chat sees the builder's calls, a correction made mid-build is not lost, and a throwaway proof has a size of its own. aym-skills, aym-story and aym-lab move to 0.7.0; aym-gtm is unchanged and stays at 0.6.1.

### New

- **Decisions during build.** Every plan now ends with a `## Decisions during build` section, empty at approval, with four headings: Interpretations, Deviations, Tradeoffs, Open questions. implement-this writes one dated line there at the moment it reads an ambiguous line one way, departs from the plan, picks between options or finds something to confirm, before the slice's commit, so the commit carries it. A plan approved before 0.7.0 gets the empty section added once. Small one-card jobs with no plan file keep their calls in the card. The Check paste line now reads "against <plan>, including its Decisions during build section".
- **Keep that offer.** When a phase included a correction to how the agent works (a change to its method or rules, not a one-off fix to the work and not an answer to a check's own question), the stop card adds one line: `Keep that: You asked me to X. Keep that for next time? (yes / no)`, once per correction. A yes is the explicit request learn-from-work needs; it still writes a reviewable candidate and never a rule or a skill edit. If aym-lab is not installed the card says so.
- **A standing-rule check in learn-from-work.** Before saving, the skill reads the house rules, the user's standing instructions and the owning project's rules file. A lesson that contradicts a line in any of them is rejected with the line quoted and three ways out: revise it, drop it, or change the rule as its owner's separate job. Stricter or narrower than the rule is not a contradiction.
- **Spike size.** work-my-way's Size the job gains a fourth row for one "can this even work?" question: state the question and a two-line plan in the card, build on a scratch branch of the repository (the house rules' one named exception to keeping scratch work outside it; the branch never merges), or in the scratch folder when the question needs no repository code, and report the answer with its evidence. Stops after each phase stay on. No plan file, no Check and no Ship, because nothing ships; a yes restarts the real build at Clarify as substantial work. Anything you plan to keep is not a spike. "Can this even work?" now routes to Clarify.

### Library

- The AI-DLC study (`library/dissections/awslabs-aidlc-workflows/dissection.md`, MIT-0 source at commit `3fa4f7c`) adds six proposed mechanics, all review pending: a build diary of judgment calls, a once-only offer to keep a correction, a rule gate that rejects a narrower rule contradicting broader policy, a throwaway spike that restarts the real build, learned rules kept beside the method, and keep, modify or redo at a gate. Two items were seen and deferred: a hook that blocks building before plan approval, and source tags on spec claims.

### Checks

- Each change was exercised by fresh workers following the source files: a two-slice build whose planted ambiguities landed in the plan's section inside the slice commits (the old skill with the old plan shape left the plan untouched), a one-card fix that created no section, a mixed transcript that produced exactly one Keep that line, a contradicting lesson rejected with the rule quoted beside a stricter one that was kept, and a feasibility question sized as a spike beside a keeper that was not. Three independent checks in fresh chats passed; the last at `1b49d77` with no findings.

## 0.6.1 (2026-10-26)

- One rule for who checks: every substantial job (code, research, writing, data, a skill) ends with its Check in a fresh chat or the other tool, labelled independent. A helper the working chat starts is labelled "helper review" and never counts as independent; the chat that did the work labels its own look self-review. check-this, the task contract, build-skill, learn-from-work and dissect-this now all say the same thing. Skills in the other plugins that end a substantial job (the GTM skills, blog-it, create-my-portfolio, test-my-knowledge, build-skill, dissect-this, learn-from-work) carry the rule in their own "Independent check" section, and "run all phases" now stops before Check. The rule applies to substantial runs only (files you'll rely on, send from or share); explain-it-my-way, install-check and pressure-test-my-skills say in one line why they need no separate check.

## 0.6.0 (2026-10-25)

Independent checks you can trust, and security reviews in every phase.

### New

- **Builder and checker records.** Work built in slices keeps three files in `docs/agents/`: `build.md` (the builder's own rows, always labelled self-check), `checks.md` (written only by an independent checker in a fresh chat or another tool, against an exact commit) and `status.md` (one line per workstream).
- **A merge gate.** `check-this/scripts/agents_gate.py check` refuses a merge while a slice has no independent pass, a pass is for older code, a check was committed together with other files, a builder row claims more than `built`, or the branch changed code without a passing security check. `ship-this` runs it before every merge.
- **Security reviews in every phase.** Every `check-this` mode runs an 8-point security pass (secrets, injection, logins and permissions, outside input, dependencies, data exposure, settings, AI and agent risks) and reports findings with file and line, or "no findings" with what it covered. Every plan gets a Security section, a short list of what could go wrong. The house rules gain five secure-coding rules.
- **A paste-back block.** A check that finds problems ends with a numbered "Paste into the build chat" block (file, line, what's wrong, suggested fix), and "recheck" runs the same check on the new commit.
- **Fresh-chat prompts.** The stop card gains a `New chat:` line at natural breaks, with a complete line to paste, so long sessions move to a fresh chat without losing state.
- **Parallel work rules.** Claude Code and Codex can build at once: one worktree, branch, plan file and test database per workstream, and `status.md` says who owns which files.
- **A security policy.** The repository ships a `SECURITY.md` that says how to report a problem privately.

### Changed

- An independent check never fixes the work it checks, even when asked; it sends the fixes back to the build chat. Fixes stay available for a plain review of your own file and for simplify.
- Agents may commit finished slices on their own feature branch without asking; committing to `main`, pushing and merging still need a yes.
- `ship-this` commits as the identity your instructions name, and confirms the configured identity before a session's first commit when none is named.
- AI-attribution rules are out of the skills; they belong in your own personal and project instructions.
- `aym-gtm` is no longer part of this collection.

### Upgrading

Projects that already use agent records need one security check recorded in `checks.md` before their next merge, or the gate refuses it.

## 0.5.0 (2026-10-22)

- Skills stop instead of guessing. When a step says ask or confirm and nobody can answer, a skill writes nothing that depends on the answer and puts the question in its reply; a read-only report may use a default it names. Questions come one at a time.
- `ship-this` checks the commit author before committing and stops if it is an AI or tool name in a project that bans AI attribution.
- `create-my-portfolio` asks which work to use when none is named, instead of picking one.
- `dissect-this` saves its report and adds the lessons it finds to the mechanics library, marked for review; a plain "explain" saves the report only.
- Sharper descriptions for `work-my-way`, `implement-this`, `check-this`, `explain-it-my-way` and `build-skill`, so they are picked when a request doesn't name them. In a 26-skill routing test the right skill was chosen for 25 of 26 plain requests, and no skill for 6 of 6 ordinary questions.
- `aym-gtm`: one shared ICP-fit rule across four skills, open deals protected from the CRM export through to play-build and daily-plan, and fixes from a quality review.
- Smaller fixes: one proof-level scale shared by `blog-it` and `create-my-portfolio`; the learner ledger says what to do when its helper reports an error; `check-this`, `install-check`, `build-skill` and `test-my-knowledge` descriptions match what they do.

## 0.4.0-rc.2 (2026-10-21)

- The public copy lives in the `agent-skills` repository (README title to match) and its marketplace is named `aymabdalla`, so plugins install as `<plugin>@aymabdalla` and the plugin and marketplace names no longer repeat.
- Release copies are exported from one source: the export swaps the source's default folders and install rules for generic ones and refuses to publish if any source default is left or a skill's wording has drifted.

## 0.4.0-rc.1 (2026-10-20, updated 2026-10-21)

- New plugin `aym-gtm` with ten GTM engineering skills: `icp-define`, `data-quality`, `account-book`, `signal-score`, `play-build`, `outreach-draft`, `daily-plan`, `crm-sync`, `funnel-review` and `motion-map`. They read and write plain files, work with any CRM, never send, and ship with made-up example data.
- `install-check` gained a review mode for what is already installed.
- The core plugin moved into `plugins/aym-skills`, so every plugin folder holds only its own manifests and skills.
- The learner ledger shared by `explain-it-my-way` and `test-my-knowledge` updates through a helper script; a half-right answer counts as missed.
- Generic wording: the skills speak about "the user" and read personal folders (outputs, scratch, library, toolkit file) from the user's own instructions, with defaults. `build-skill` works without a mechanics library and says how to start one. `work-my-way` works when `aym-lab` is not installed. Each plugin folder has its own LICENSE and README.

## 0.3.1-rc.1 (2026-10-19)

- The stop card lists saved paths and "Needs from you". "Run all phases" goes straight through and still prints every card.
- `ship-this` can sync (pull, commit, push) and merges only when the user says "merge".
- New `install-check` skill in `aym-lab`: download, build your own, or skip, before installing anything.
- Setup snippets for making `work-my-way` the default, and a Codex marketplace file.

## 0.3.0 (2026-10-18)

- Consolidated into a core plugin of seven skills routed by `work-my-way`, with a stop after every phase, plus two side plugins: `aym-story` (explanations, quizzes, articles, portfolio cases) and `aym-lab` (dissecting systems and building, testing and improving skills).
