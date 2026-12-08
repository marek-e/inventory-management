---
name: vue-audit
description: Analyze the structure of Vue components in client/src (one file, a folder, or the whole app) and report ranked, evidence-backed suggestions for render performance, code reuse, and dead code. Report only; it changes no files.
argument-hint: "[file or folder, default client/src]"
disable-model-invocation: true
---

# Vue audit

Produce a ranked report of optimizations for the Vue 3 client: what to change, where, why it matters, and roughly how. **This skill changes no files.** The user decides what to apply. Per CLAUDE.md, any significant `.vue` edit is then delegated to the `vue-expert` subagent, so write each finding so it can be handed to that agent as-is.

Target = the argument if given (a file or folder), else `client/src`.

## Workflow

### 1. Take the inventory

Run once from the repo root. Always scan all of `client/src`: reuse and duplication only show up by comparing against the other files. When the target is narrower, `--focus` limits the report to it:

```bash
out=$(mktemp /tmp/vue-inventory.XXXXXX); node .claude/skills/vue-audit/scripts/vue-inventory.mjs client/src --focus <target> > "$out"; wc -l "$out"; echo "$out"
```

Drop `--focus` when the target is `client/src` itself. Then read the file it printed. Sections:
- **Files**: line counts per block (template/script/style), script style (`script setup`, `options+setup()`, `options`), and counts of ref/computed/watch/v-for.
- **Local imports**: who uses which composable, util, and component. Tells you what already exists to reuse.
- **Heuristic flags**: candidate problems with `file:line`.
- **Dead-code leads**: setup() returns the template never uses, unused `<script setup>` bindings, and scoped CSS classes nothing references, with a line estimate.
- **Duplication**: blocks of 8+ lines repeated across files, grouped by how many files share them.

Flags and leads come from text matching. They point you where to look; they aren't findings yet.

### 2. Verify every lead by reading the code

Open each flagged location and decide whether it is a real problem. Typical false positives:
- A `get*()` helper called inside a `v-for` with the row as its argument (`getStockStatus(item)`) is per-row formatting and can't become a `computed`. It only matters if it does real work, like filtering or sorting a list.
- `.sort()` on a copy (`[...list].sort()`, `Object.values(x).sort()`) is fine. It's a bug only when it sorts a `ref`'s array or a `computed`'s result in place.
- `:key="index"` on a static list that never reorders, filters, or holds state is harmless. Under a filter or sort it's a real bug.
- Duplicated CSS that differs in a few values may be intentional theming. Diff the blocks before calling them duplicates.
- A setup() return the template doesn't use may still feed another computed. It's dead only if nothing that *is* rendered depends on it. A CSS class may be applied from data (`:class="item.priority"`) or from global code. Grep for the class before calling it dead.

Read `references/patterns.md` for the full checklist, what good looks like in this repo, and how to judge impact.

### 3. Look beyond the flags

The script doesn't see these. Check them by reading the target:
- **Hardcoded numbers that must agree with each other**: SVG geometry (`r`, circumference, `stroke-dasharray`), chart scales, goal and limit constants. A mismatch is a visible bug, and only reading catches it.
- **Watchers and loading**: a `watch` on filters that refetches everything when only one dataset depends on that filter; fetches that could run in parallel (`Promise.all`) but run in sequence; a full-page loader that blanks the view on every filter change.
- **Large components** (over ~400 lines): list the distinct responsibilities (data loading, each chart, each table, each modal's state) and name the extraction seams.
- **Shared state and helpers**: logic copied across views that belongs in a composable (`useFilters` and `useI18n` are the models to follow), or formatting that duplicates `utils/currency.js`.
- **Template-level duplication**: the same markup shell (modal header + close button, stat cards, status badges) repeated across components, even where CSS class names differ.
- **App-wide, when the target is the whole app**: does `client/src/main.js` import every view eagerly? Route-level `() => import()` is the cheapest bundle win.

### 4. Rank and write the report

Rank by **impact ÷ effort**, not by count. One shared `BaseModal` that removes ~600 duplicated lines outranks twenty template helper calls. A real bug (wrong row after filtering, mutated computed, mis-scaled chart) outranks any cleanup.

Use this template:

```markdown
# Vue audit: <target>

<2-3 sentences: overall shape, the biggest win, anything that is fine and should be left alone.>

## Findings

### 1. <Imperative title, e.g. "Extract a BaseModal shell from 6 modals">
- **Kind**: Correctness | Performance | Reuse | Cleanup
- **Impact**: High | Medium | Low (<one-line reason, with numbers: lines removed, requests saved, KB deferred>)
- **Effort**: S | M | L
- **Where**: `client/src/components/CostDetailModal.vue:153-215`, `...`
- **Why**: <what happens today and why it costs something>
- **Suggestion**: <the change, with a short before/after snippet or the new API (props, slots, emits, composable signature)>
- **Hand-off**: <one sentence a caller can pass to vue-expert to implement it>

### 2. ...

## Checked and fine
- <things that looked suspicious but are OK, and why; this stops the next reader from re-checking them>

## Outside this target
- <only for a file or folder target: app-wide issues you noticed in passing, one line each with file:line. Don't rank them.>

## Not covered
- <anything skipped, e.g. runtime profiling or a visual check, which need the app running>
```

Keep it to the findings worth acting on: usually 5–10 for the whole app, 2–5 for a single file. Merge related leads into one finding: all six `.modal-overlay` copies are **one** finding, not six. Dead CSS and dead computeds in one file are one Cleanup finding.

## Boundaries

- Read-only: no edits, no new files in the repo, no installs, no builds. The inventory output goes to `/tmp`.
- Component style: `client/CLAUDE.md` prefers the Composition API, and components that mix the Options and Composition APIs (`setup()` inside `export default {}`) go against that. When you propose a new component or composable, write it with `<script setup>`. Converting an existing file doesn't change runtime cost, so don't rank it as a performance finding. Mention it as part of a finding that already touches that file.
- Every claim cites `file:line`. If you estimate a size or line saving, say how you counted.
