---
name: saas-redesign
description: Redesign the Vue client into a SaaS layout (left sidebar, sticky filter toolbar, design tokens, dark mode) in gated, committed, resumable phases.
disable-model-invocation: true
---

# SaaS redesign

Turn `client/` from a top-nav app into a SaaS interface: a collapsible left sidebar, a sticky toolbar holding the page title and filters, token-based styling, and light/dark/system themes. The work runs as **phases**. A phase is done when its **gate** is green and its commit exists. Never start a phase while the previous gate is red.

Paths:
- `ROOT`: the repo root you were invoked in (`git rev-parse --show-toplevel`)
- `SKILL_DIR`: `ROOT/.claude/skills/saas-redesign`
- `SCRATCH`: this session's scratchpad directory + `/redesign`
- `APP_URL`: `http://localhost:3000` unless the user gave another

## Ground rules

- **Design source of truth**: `DESIGN.md` at ROOT (layout, component patterns, token names) and `client/src/styles/tokens.css` (values), both versioned in the repo. Where `DESIGN.md` and this skill disagree, `DESIGN.md` wins. A new token or pattern goes into those files, never only into a component.
- **Styles and markup only**: change `<template>`, `<style>`, route `meta`, locale files, and the new files named below. Script logic in views, `client/src/api.js`, the existing composables and `server/` stays identical. The only script changes allowed:
  - imports and calls of the new composables (`useTheme`, `useSidebar`, `useModalDismiss`), plus the refs those calls need
  - imports and `components` registration of `@lucide/vue` icons and of the new components (`AppSidebar`, `AppToolbar`, `ThemeToggle`), in any file being redesigned; `App.vue` may also drop registrations of components that moved into the sidebar or toolbar
  - a color or size string literal that only feeds a `:style`/`:fill` binding, replaced by the equivalent `'var(--token)'` string
  - comments
- **Tokens everywhere**: every color, space, radius, shadow, font size, weight, line height, duration, z-index and component size in `client/src` is `var(--…)`. Allowed literals: `0`, `1px`/`2px` hairlines, percentages, `fr`, and the breakpoints. A size that is not spacing (chart height, column width) gets a named token under "Component sizes" in `tokens.css`. `--space-*` is for gaps and padding only, never arithmetic like `calc(var(--space-16) * 5)`.
- **Breakpoints**: `max-width: 1024px` and `max-width: 640px`, written identically in CSS and in `matchMedia` (CSS variables don't work in media queries).
- **i18n**: every new user-visible string, aria-labels included, goes through `t()` with keys in both `client/src/locales/en.js` and `ja.js`. Hardcoded strings that already exist stay as they are; list them as deferred in the final report.
- **Icons**: `@lucide/vue` components replace every icon-like inline `<svg>`. SVGs that draw data (charts, sparklines, gauges) stay hand-written and get tokenized. Decorative icons get `aria-hidden="true"`.
- **ARIA**: use native buttons, `aria-pressed`, and disclosure buttons (`aria-expanded`). Never `role="menu"` or `role="radiogroup"`, which promise arrow-key models these controls don't have.
- **Scope**: only views registered in `client/src/main.js` are redesigned. Unrouted views (e.g. `views/Backlog.vue`) stay untouched.
- **Delegation**: create and edit every `.vue` file through the `vue-expert` subagent (`model: sonnet`), as CLAUDE.md requires.
  - Write the shared brief once to `SCRATCH/brief.md`: ROOT as an absolute path ("read and edit only under ROOT"), these ground rules, pointers to `DESIGN.md`, `tokens.css` and `SCRATCH/route-map.md`, and "do not run `npm run build`; report any new token or i18n key you need".
  - Each delegation adds the phase's goal and files to that brief.
  - You edit `.js`, `.css`, `.html` and `.md` yourself, run every build, and run the gate yourself. A subagent's report is a claim; the gate is the check.
- **Commits**: one per phase, after a green gate.
  - Stage only the files this phase owns (`git add <files> DESIGN.md`); `git status --porcelain -- client` must then list nothing else.
  - Subject: `redesign(<phase-id>): <what changed>`. Body: a `Gate:` line with one word per gate item (e.g. `Gate: build ok; shots ok; console ok (baseline); filters ok; shell ok; a11y ok`).
  - The message ends with its own last line: no trailers, no attribution.
  - Leave `client/.npmrc` and `.gitignore` as they are.

## Phases

| phase-id | scope |
|---|---|
| `foundations` | DESIGN.md, tokens, font, theme bootstrap, icon dependency, new composables |
| `shell` | App.vue layout, sidebar with its footer controls (theme, language, profile), toolbar, filter bar, route meta, global classes |
| `view-<Name>` | one per routed view, in route order (e.g. `view-Dashboard`) |
| `modals` | every modal component |
| `final` | sweep, review, fixes, dark-ready switch |

View phases touch disjoint files, so their *editing* may run in parallel while their gates and commits stay one at a time:
1. Delegate every `view-*` edit at once, one subagent per view, each allowed to edit only its own view file and to report any token or i18n key it needs.
2. When all have returned, copy each edited view to `SCRATCH/views/<Name>.vue`, then restore the originals with `git checkout -- client/src/views`. The working tree now matches the last commit again.
3. In route order, for each view: copy its file back, add the tokens and i18n keys it reported, run the gate, fix within that file, and commit. Each gate then checks exactly the state its commit records.

## Phase 0: Preflight (every run; no commit)

1. **Branch**: if the current branch name contains `redesign`, stay on it. Otherwise switch to `redesign/saas-sidebar`, creating it from HEAD if needed. If git refuses because the branch is checked out in another worktree, stop and tell the user.
2. **Resume**: `git log --format='%s%n%b' main..HEAD` lists this branch's commits. A phase is complete when its `redesign(<phase-id>)` commit has a `Gate:` line. Continue at the first phase in the table that isn't complete. If `final` is complete, report and stop.
3. **Clean tree**: `git status --porcelain -- client DESIGN.md` must print nothing. If it prints anything, stop and ask the user to commit or stash; their changes are theirs to handle.
4. **Servers**: if `APP_URL` and `http://localhost:8001/docs` both answer, reuse them. Otherwise start only the missing one, in the background:
   - frontend: `cd client && npm run dev -- --port <APP_URL port>`
   - backend: `cd server && uv run python main.py`

   Never kill a process you did not start, and never run `.claude/commands/start.md`, which kills whatever holds the ports.
5. **Browser**: drive it with the Playwright MCP tools. If they report that the browser is in use, leave it alone (another session owns it) and use the `agent-browser` CLI with its own `--session` instead. It covers viewport, eval, console, errors, network requests and screenshots.
6. **Route map**: write `SCRATCH/route-map.md` with one row per route in `client/src/main.js`.
   - Row order: the current nav order in `App.vue`, which becomes route order in `shell`.
   - `navKey`: the existing nav label key, or `nav.<path>` if it is hardcoded (to be added in `shell`).
   - `titleKey`: the key the view's page heading uses, or `navKey` if it has none.
   - `icon`: a lucide icon name.
   - `filters`: every `useFilters()` ref the view reads, named `period`, `location`, `category` or `status`, with file:line citations. Mark each filter `api` (it reaches a query param in `client/src/api.js`; cite the line) or `client` (used only in computeds).
   - `modals`: the modals the view triggers, found with `grep -n 'Modal' <view> App.vue`. Record any that are unresolved (referenced but with no file) as pre-existing.

   The step is done when every row has every cell filled, with citations for filters.
7. **Baseline** (first run only):
   - Run the gate's screenshot matrix into `SCRATCH/baseline/`.
   - Record each route's console errors in `SCRATCH/baseline/console.txt`.
   - Save `curl -s localhost:8001/openapi.json | shasum` as the backend fingerprint.
   - Write every problem already visible to `SCRATCH/known-issues.md` as `pre-existing`.

## Phase `foundations`

1. **`DESIGN.md`**: read it in full; every later phase builds what it describes. If it is missing, stop and tell the user: it is the spec this skill implements.
2. **Tokens**: import `client/src/styles/tokens.css` first in `client/src/main.js`. If the file is missing, stop and tell the user.
3. **`client/index.html`**: add to `<head>`:
   - preconnects to `fonts.googleapis.com` and `fonts.gstatic.com` (crossorigin)
   - the stylesheet `https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap`
   - this blocking script, placed before the module script:
     ```html
     <script>
       (function () {
         var DARK_READY = false; // `final` flips this; until then `system` means light
         var p = localStorage.getItem('app-theme') || 'system';
         var dark = p === 'dark' || (DARK_READY && p === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
         document.documentElement.dataset.theme = dark ? 'dark' : 'light';
       })();
     </script>
     ```
   `DARK_READY` keeps users whose OS is dark on the light theme while views are only partly converted.
4. **Icons**: `cd client && npm install @lucide/vue > SCRATCH/npm.log 2>&1`. Only `package.json` changes, because the lockfile is gitignored on purpose.
5. **Composables** in `client/src/composables/`, as module-level singletons shaped like `useFilters.js`:
   - `useTheme.js`:
     - `preference` ref (`light` | `dark` | `system`), persisted under `app-theme`
     - `resolved` computed, using the same `DARK_READY` constant as the inline script
     - a watcher that sets `document.documentElement.dataset.theme`
     - a `matchMedia` listener while the preference is `system`
   - `useSidebar.js`:
     - `collapsed`, persisted under `app-sidebar-collapsed`
     - `drawerOpen`
     - `toggleCollapsed`, `openDrawer`, `closeDrawer`
   - `useModalDismiss.js`: copy `SKILL_DIR/references/useModalDismiss.js`. It is proven: it handles Esc, focus moving in, a Tab trap, and focus return, with a fallback to `#app-hamburger` when the trigger is inert.

Expected after this phase: the UI looks the same as before, apart from the font.

## Phase `shell`

Build what the **Layout** and **Routes** sections of `DESIGN.md` describe:

1. **Routes**: reorder `client/src/main.js` to route-map order, and give every route `meta: { navKey, titleKey, icon, filters }`. Add any missing `nav.*` keys, such as `nav.reports`.
2. **Global styles**: move the unscoped `<style>` block out of `App.vue` into `client/src/styles/base.css`, imported after `tokens.css`. Tokenize it and restyle the shared classes to the **Components** spec.
   - For badges, restyle `.badge` and every existing modifier found by `grep -rohE 'badge[ .\"-][a-z-]+' client/src | sort -u`. Many are computed in script, so keep their names.
3. **`AppSidebar.vue`**:
   - Brand at the top: company name and subtitle, or a monogram when collapsed.
   - Nav built from `router.options.routes` with `RouterLink`, which sets `aria-current="page"` itself. Delete the manual `:class="{ active }"` logic.
   - A collapse toggle with `aria-expanded` and an `aria-label`.
   - A footer holding `ThemeToggle`, then `LanguageSwitcher`, then `ProfileMenu`.
   - Restyle the internals of `LanguageSwitcher` and `ProfileMenu` here, in their own files: disclosure buttons that open upward popovers. Collapsed, they show only the globe icon and the avatar.
   - `AppSidebar` re-emits `show-profile-details` and `show-tasks`, and `App.vue` listens on `<AppSidebar>`.
4. **Drawer** (`max-width: 1024px`):
   - The sidebar slides in over a scrim, and focus moves into it.
   - Tab stays inside the drawer.
   - Esc, a scrim click, a route change and opening a modal all close it, and focus returns to the hamburger (`id="app-hamburger"`).
   - The trap stands down while a modal is open.
5. **`ThemeToggle.vue`**: a `role="group"` of three `aria-pressed` buttons (lucide `Sun`, `Moon`, `Monitor`), each showing the focus ring even when pressed. In the collapsed rail it is one button that cycles, with an `aria-label` naming the current theme.
6. **`AppToolbar.vue`**: sticky. On the left, the hamburger (drawer widths only) and an `<h1>` with `t(route.meta.titleKey)`. On the right, `FilterBar`.
7. **`FilterBar.vue`**: render only the selects in `route.meta.filters`, at `--control-height-sm`. Show the reset button only when a filter in `route.meta.filters` is active. Filter state and its effects stay exactly as they are.
8. **`App.vue`**: a grid shell with `<AppSidebar>` and a content column (`<AppToolbar>` over `<main>`). The modal and task logic stays as it is.
9. **i18n**: add `layout.*` keys (collapse/expand sidebar, open/close menu) and `theme.*` keys (label, light, dark, system) to both locales.

## Phase `view-<Name>` (repeat for each route)

For the view file:
1. Delete its page heading; the toolbar shows `titleKey` now. Keep a descriptive subtitle as a muted `<p>` if there is one.
2. Use the shared classes from `base.css`, and delete scoped rules that duplicate them.
3. Tokenize every literal in `<style>`, inline `style=""`, SVG `fill`/`stroke` attributes, and the script string literals the ground rules allow. Charts follow the **Charts** spec. Elements with click handlers keep `cursor: pointer`.
4. Replace icon SVGs with lucide components.
5. Lay out the page per the **Pages** spec, including the breakpoint collapses.

The phase is done when every **completion grep** prints nothing for the file, or each remaining hit is justified in the commit body:
```sh
grep -nE '#[0-9a-fA-F]{3,8}\b|rgba?\(' F
grep -nE '[0-9]+px' F | grep -vE '\b[12]px\b|max-width: (1024|640)px'
grep -nE '[0-9.]+r?em\b|line-height: *[0-9.]+;|z-index: *-?[0-9]|font-weight: *[0-9]' F
grep -nE 'calc\(var\(--space-[0-9-]+\) *\*' F
```

## Phase `modals`

Every modal component found in the route map gets:
- the **Modal** anatomy from `DESIGN.md`
- `useModalDismiss(() => <isOpen>, <close>, panelRef)` with `ref="panelRef"` on the panel
- monospace text in `--font-mono`

The completion greps must come back clean for each file.

## Phase `final`

1. **Dark-ready**: set `DARK_READY = true` in `client/index.html` and in `useTheme.js`, and delete the "Status: target design" note at the top of `DESIGN.md`.
2. **Sweep**: run the completion greps across `client/src`, excluding `styles/tokens.css` and unrouted views. Fix what they find.
3. **Review**:
   - Write `git diff <base>..HEAD -- client DESIGN.md` to `SCRATCH/final-review.diff`, where `<base>` is the parent of the `foundations` commit.
   - Spawn the `code-reviewer` agent (`model: sonnet`) on that file, with the ground rules. It has no Bash.
   - Check each finding against the code before acting on it, and classify it as a regression (fix), a new-code defect (fix), pre-existing (deferred) or a false positive (drop).
4. Run the full gate, every route.
5. Commit, then report to the user:
   - the phases done
   - the `SCRATCH` screenshot folders
   - the deferred items, from `known-issues.md` and the review

## Gate

Run every item in order. If any item goes **red**, fix it within the current phase and rerun the whole gate. Items marked *(shell+)* apply from the `shell` phase onward; *(modals+)* from `modals` onward.

A problem is red only when this phase introduced it, or it sits in a surface this phase or an earlier one converted. Everything else goes in `SCRATCH/known-issues.md` as `<owning phase-id>: <problem>`. A phase's gate must clear the entries it owns.

1. **Build**: `cd client && npm run build > SCRATCH/build.log 2>&1; echo EXIT=$?`. Green when `EXIT=0` and `grep -nE 'error|Error' SCRATCH/build.log | head -20` prints nothing.
2. **Screenshot matrix**: every route at three sizes:
   - 1440×900 light
   - 1440×900 dark
   - 800×1000 light

   To set the theme, run `localStorage.setItem('app-theme', '<light|dark>')`, then reload. Shoot the routes this phase changed as full-page images and the rest at viewport size, into `SCRATCH/<phase-id>/<route>-<theme>-<width>.png`.

   Combine each variant into one contact sheet (`magick montage` or PIL) and Read the sheets. Open a full-size image for each route this phase changed and for anything suspect on a sheet.

   Green when nothing it owns shows overlap, clipping, unreadable text, unstyled elements or wrong-theme surfaces. Dark mode is judged only on converted surfaces: `foundations` skips it, `shell` judges the sidebar, toolbar and filter bar, and `view-<Name>` judges its whole route.
3. **Overflow**: at 800 wide on every route, `document.documentElement.scrollWidth <= innerWidth`. *(shell+)* Also take a 1024×768 screenshot: the sidebar is a drawer there, and the hamburger shows.
4. **Console**: no route logs an error missing from `SCRATCH/baseline/console.txt`. If the backend fingerprint changed, re-baseline the console errors first.
5. **Filters**: on each route, change one select per filter.
   - `api` filters: green when `browser_network_requests` shows a fresh `/api/` request carrying the new value.
   - `client` filters: green when a visible value differs before and after.
   - *(shell+)*: set a filter on a route that shows it, then navigate to a route that hides it. No reset button shows.
6. **Shell** *(shell+)*:
   - At 1440, collapse the sidebar: it is 64px wide, shows icons only, and stays collapsed after a reload. Expand it again.
   - At 800, the hamburger opens the drawer. Tab N+1 times, where N is the number of focusables in the drawer: focus stays inside. Esc closes the drawer and leaves `document.activeElement` on the hamburger. A nav link navigates and closes the drawer.
   - Each theme button sets `data-theme` and persists across a reload.
   - In the footer popovers, Enter on a focused item activates it.
7. **A11y**:
   - Run `SKILL_DIR/references/contrast-check.js` through the browser's evaluate on every route this phase changed, in both themes. `failures`, `missing` and `renderedFailures` must be empty for surfaces this phase owns.
   - *(shell+)*: the active nav link has `aria-current="page"`.
   - *(shell+)*: Tab from the top of the page; the focused control shows a ring (screenshot).
   - Durations come from tokens:
     ```sh
     { git diff --name-only HEAD -- client/src; git ls-files --others --exclude-standard -- client/src; } | grep -v 'tokens\.css$' | xargs grep -nE '(transition|animation)[^;]*[0-9.]+m?s'
     ```
     This must print nothing. `final` runs it across all of `client/src`.
8. **Modals** *(modals+)*:
   - Open every modal from its trigger and check both themes.
   - Tab N+1 times: focus stays in the dialog.
   - Esc closes it, and `document.activeElement` is the trigger, or the hamburger if the trigger is gone. It is never `BODY`.
   - Repeat for Tasks and Profile opened from the drawer at 800 wide.
