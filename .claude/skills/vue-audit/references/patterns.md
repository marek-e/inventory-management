# Vue audit patterns

What to look for, how to tell a real problem from noise, and what to recommend. Patterns are grouped by kind. Each one says why it matters, so you can judge cases the list does not cover.

## Contents
1. Correctness issues that look like performance issues
2. Render performance
3. Data loading and reactivity cost
4. Bundle size
5. Code reuse
6. Dead code
7. This repo's existing building blocks
8. Judging impact

---

## 1. Correctness issues that look like performance issues

Rank these first: they are user-visible bugs.

- **`:key="index"` on a list that filters, sorts, or holds per-row state** (inputs, expanded rows, transitions). When a row is removed, Vue reuses the DOM of the wrong row. Recommend a stable id (`sku`, `id`, `month`), as CLAUDE.md asks.
- **In-place mutation of reactive or computed data**: `computedList.value.sort()` or `props.items.sort()`. It mutates the source, can trigger render loops, and corrupts other consumers. Recommend `[...list].sort()` or `toSorted()`.
- **Derived data copied into a `ref`** and updated by hand in a watcher, so it goes stale. Recommend a `computed`. CLAUDE.md: raw data in refs, derived data in computed.
- **Hardcoded constants that must agree**: a donut scaled by `* 440` while its circle has `r="65"` (circumference 408) and `stroke-dasharray="… 408"`, so the segments overrun the ring. Check that every magic number is derived from the same source (`const C = 2 * Math.PI * r`). Recommend one named constant, ideally with the repeated SVG elements driven by a `computed` array.
- **Date parsing without validation** (`new Date(x).getMonth()` on possibly missing input). It renders `NaN`. Not a performance issue, but report it if you see it.

## 2. Render performance

Every reactive change re-runs the component's render function, so the template's cost is paid on every keystroke, filter change, and modal toggle.

- **Aggregate work called from the template**, e.g. `getForecastsByTrend('up')` used 9 times, or `getOrdersByStatus(s)` that filters the whole array. Each call re-filters on every render. Recommend one `computed` that groups once (`forecastsByTrend = computed(() => groupBy(...))`) and template reads like `forecastsByTrend.up`.
- **`v-for` over a function call or an inline `.filter()`/`.sort()`**: same cost, plus a new array identity each render. Recommend a `computed`.
- **Per-row helpers** (`getStockStatus(item)` inside a `v-for`) are fine when they're cheap: a comparison or a string lookup. Leave them alone. Only flag them when they loop over another collection per row (O(n·m)). In that case, recommend precomputing a lookup map in a `computed`.
- **`v-if` together with `v-for` on the same element**: `v-if` takes priority in Vue 3 and can't see the loop variable. Recommend filtering in a `computed`.
- **Large static SVG/markup inside frequently re-rendered components**: Vue hoists static nodes, so the runtime cost is small. The real cost is readability and duplication. Classify these as Reuse (icon components), not Performance.
- **Modals mounted with `v-if` vs `v-show`**: for rarely opened, heavy modals, `v-if` is right because it defers mounting. Don't recommend `v-show` unless a modal toggles often and is expensive to mount.

## 3. Data loading and reactivity cost

- **Sequential awaits** for independent endpoints. Recommend `Promise.all`; the saving is wall-clock latency, so state it as the number of round trips removed.
- **A filter watcher that refetches everything**: inventory endpoints don't take `month` (CLAUDE.md). A `month` change that refetches inventory is wasted work. Recommend watching only the filters each dataset depends on.
- **`deep: true` watchers on large arrays**: they traverse the whole structure on every change. Recommend watching a specific field or a computed key.
- **Hardcoded placeholder values held in a `ref`**, like `ref({ fulfilled: 187 })` or `ref(96.8)`. They're constants posing as state. Low impact; mention them only as a cleanup.

## 4. Bundle size

- **Eagerly imported route views** in `client/src/main.js`. Every view ships in the initial bundle. Recommend `component: () => import('./views/X.vue')`. The dashboard (`/`) can stay eager. This is usually the single best bundle win for the least effort. If you want numbers, suggest that the user run `npm run build` and compare chunk sizes. Don't run the build yourself unless asked.
- **Locale files**: `useI18n` imports both `en` and `ja`. Lazy-loading the inactive locale is a small win. Mention it only if the locales are large.

## 5. Code reuse

Extract only when the copies **change together**. Two blocks that happen to look alike today but serve different features can stay separate. Say which case applies.

- **Modal shell** (`Teleport` + `Transition` + overlay + container + header with close button + footer, plus ~50–180 lines of identical scoped CSS in each modal). Recommend a `BaseModal.vue` with props `isOpen` and `title`, slots for `default` and `footer`, emit `close`, and Escape-to-close plus focus handling built in once. Quantify it: sum the duplicated lines the inventory reports.
- **Repeated CSS** (`.btn-secondary`, `.info-grid`, `.summary-label`, priority/status badges). Shared component-level styles belong either in the extracted component or in global styles in `App.vue`. Prefer moving them into the component that owns the markup.
- **Status and priority badges**: a class map plus a label lookup repeated across views and modals. Recommend a `StatusBadge.vue`, or a small `utils/status.js` returning `{ label, className }`.
- **Stat/summary cards**: the same card markup across views. Recommend a `StatCard.vue` with `label`, `value`, and an optional `variant`.
- **Inline SVG icons** repeated across files (the close-button X in all modals). Recommend an `icons/` folder of tiny components, or a single `Icon.vue` with a `name` prop.
- **Formatting helpers** (`formatDate`, percentage, `toLocaleString`) redefined in several components. Recommend moving them next to `utils/currency.js` (e.g. `utils/format.js`).
- **Large views** (over ~400 lines, several unrelated sections). Recommend extracting presentational child components per section, and composables for the data logic (`useDashboardData`). Name the seams concretely: which refs and computeds move where.

## 6. Dead code

Dead code costs reading time and bundle bytes. Dead computeds also cost render time: a computed referenced from `return {}` but not from the template never runs, but one that a live computed depends on does.

- **Unused setup() returns and unused `<script setup>` bindings**: confirm with grep across the file. Then follow the chain: if `maxOrderCount` is unused and only reads `orderTrendData`, both go.
- **Scoped CSS for markup that no longer exists**: often left behind when a feature moves elsewhere (task UI moved into `TasksModal.vue`, a chart replaced). Scoped styles can't reach other components, so only the file's own template (and `:class` bindings fed from data) can use them. Check those, then count the lines of fully dead rules.
- Classify these as **Cleanup**. Impact is usually Low–Medium, effort S. They're good first commits because they shrink the file before a bigger extraction.

## 7. This repo's existing building blocks

Before suggesting a new abstraction, check whether one of these already covers it:
- `composables/useFilters.js`: shared singleton filter state plus `getCurrentFilters()` for API params.
- `composables/useI18n.js`: `t`, `currentCurrency`, and `translate*` helpers.
- `composables/useAuth.js`: current user.
- `utils/currency.js`: `formatCurrency`, `formatCurrencyWithDecimals`, `convertAmount`.
- `api.js`: every backend call goes through here.
- `components/FilterBar.vue`: the filter UI.

A finding that says "use the existing X" is cheaper than one that adds a new file. Prefer it.

## 8. Judging impact

| Impact | Performance | Reuse / Cleanup | Correctness |
|---|---|---|---|
| High | Work that scales with data size on every render; whole-bundle cost | 3+ copies that change together, 100+ lines removed | User-visible wrong data or rendering |
| Medium | Repeated aggregate calls on small data; an extra fetch per filter change | 2–3 copies or 30–100 dead/duplicate lines | Edge-case bug |
| Low | Micro-costs; cheap per-row helpers | Cosmetic, under 30 lines | Latent, no current trigger |

Effort: **S** = one file, under 30 min; **M** = a new component or composable plus a few call sites; **L** = touches many files or needs a design decision.

The data in this app is small (in-memory mock data), so render-cost findings rarely rise above Medium. Say so honestly rather than inflating them. Reuse and correctness usually carry the real value here.
