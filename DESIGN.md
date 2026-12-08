# Design System

> **Status: target design.** This describes the UI after `/saas-redesign` has run. Until then, `client/src/styles/tokens.css` exists but is not imported, and the sidebar, toolbar, theme toggle and composables named below do not exist yet. For changes to the current UI, follow **Principles** and use the **Tokens** values as the palette. The skill's `final` phase removes this note.

The rules for every UI change in `client/`. Values live in `client/src/styles/tokens.css`; this file names them and says how to use them. When a rule here and a habit disagree, this file wins.

## Principles
- Calm, dense, professional: slate neutrals, one blue accent, status colors only for status.
- Every color, space, radius, shadow, font size, weight, line height, duration, z-index and component size is a token: `var(--…)`. Literals live only in `tokens.css`. Exceptions: `1px`/`2px` hairlines, `0`, percentages, `fr`, and the two breakpoints.
- A size that is not spacing (chart height, column width, icon tile) gets its own named token under "Component sizes" in `tokens.css`. Spacing tokens are for gaps and padding only.
- Light and dark themes come from the same components; a component never checks the theme.
- No emojis in UI. Icons come from `@lucide/vue`, sized `--icon-size` (nav, buttons) or `--icon-size-sm` (inline).

## Tokens (see `client/src/styles/tokens.css`)
- Surfaces: `--color-bg` (behind content), `--color-surface` (cards, sidebar, toolbar, modals), `--color-surface-subtle` (table header, insets), `--color-surface-hover`, `--color-surface-active`, `--color-overlay` (scrims).
- Borders: `--color-border` (dividers, card outlines), `--color-border-strong`, `--color-border-control` (inputs, selects).
- Text: `--color-text`, `--color-text-muted` (labels, secondary), `--color-text-subtle` (placeholders; on `--color-surface` only).
- Accent: `--color-accent` (primary buttons), `--color-accent-hover`, `--color-accent-subtle` (active nav, selected row), `--color-accent-text` (links, active nav label), `--color-on-accent`.
- Status: `--color-{success|warning|danger|info}` solid for dots, bars, icons; `-text` on `-bg` for badges and alerts. Meaning: green = healthy/delivered, blue = in progress/info, yellow = attention/pending, red = critical/late.
- Charts: series `--chart-1`…`--chart-6` in that order, `--chart-grid`, `--chart-axis`.
- Spacing: `--space-1` (4px) … `--space-16` (64px), 4px scale. Radius: `--radius-sm` badges, `--radius-md` controls and nav items, `--radius-lg` cards and modals.
- Type: `--font-sans` (Inter), `--font-mono`; sizes `--text-xs` … `--text-2xl`; body is `--text-base` (14px).
- Layout: `--sidebar-width`, `--sidebar-width-collapsed`, `--toolbar-height`, `--content-max-width`, `--content-padding`.
- Component sizes: `--grid-min-stat`, `--grid-min-card`, `--modal-width`, `--modal-width-wide`, `--popover-width`, `--icon-tile`, `--avatar-sm`, `--avatar-lg`, plus view-specific ones.
- Motion: `--duration-fast`, `--duration`, `--ease`; they drop to 0 under `prefers-reduced-motion`. Layers: `--z-raised` < `--z-sticky` < `--z-overlay` < `--z-drawer` < `--z-modal` < `--z-popover`.

## Layout
- **App shell** (`App.vue`): CSS Grid, sidebar column + content column. Content column = sticky toolbar over a scrolling `main` padded by `--content-padding`, max width `--content-max-width`.
- **Sidebar** (`AppSidebar.vue`): `--sidebar-width`, `--color-surface`, right border. Top: brand. Middle: nav built from `router.options.routes` (icon from `meta.icon`, label from `meta.titleKey`). Bottom footer: theme toggle, language switcher, profile menu (opens upward).
  - Nav item: `--control-height`, `--radius-md`, icon `--icon-size` + label `--text-base` `--weight-medium` `--color-text-muted`; hover `--color-surface-hover`; active `--color-accent-subtle` bg, `--color-accent-text`, `aria-current="page"`.
  - Collapsed: `--sidebar-width-collapsed`, icons only, labels as `title` tooltip; state persists in localStorage.
  - At `max-width: 1024px`: off-canvas drawer over a `--color-overlay` scrim, opened by the toolbar hamburger (`id="app-hamburger"`). Tab stays inside the open drawer; Esc, scrim click, navigation and opening a modal close it; focus returns to the hamburger.
  - Footer controls: theme toggle = `role="group"` of three `aria-pressed` buttons. Language and profile = disclosure buttons (`aria-expanded`) opening an upward popover (`--popover-width`, `--z-popover`) of plain buttons. Collapsed rail shows only the globe icon and the avatar. No `role="menu"` or `role="radiogroup"`: they promise arrow-key behavior these controls don't have.
- **Toolbar** (`AppToolbar.vue`): sticky, `--toolbar-height`, `--color-surface`, bottom border. Left: hamburger (below 1024px) + page title (`--text-lg`, `--weight-semibold`) from `route.meta.titleKey`. Right: `FilterBar` showing only `route.meta.filters`.
- **Pages**: CSS Grid, `grid-template-columns: minmax(0, 1fr)`, `gap: var(--space-6)`, so wide tables scroll inside their card instead of widening the page. Stat rows `repeat(auto-fit, minmax(var(--grid-min-stat), 1fr))`. Breakpoints, identical in CSS and `matchMedia`: `max-width: 1024px` (drawer, two-column grids stack) and `max-width: 640px` (single column).

## Routes
Each route in `client/src/main.js` carries `meta: { navKey, titleKey, icon, filters }`. `navKey` is the short sidebar label; `titleKey` is the descriptive page title shown in the toolbar. `filters` lists the global filters the view actually reads: any of `period`, `location`, `category`, `status`. Route order is sidebar order. A new page adds its route with this meta; the sidebar and toolbar pick it up.

## Components
- **Card** (`.card`): `--color-surface`, 1px `--color-border`, `--radius-lg`, `--shadow-xs`, padding `--space-6`. Card header: title `--text-md` `--weight-semibold`, optional muted description, actions right-aligned.
- **Stat card** (`.stat-card`): label `--text-sm` muted, value `--text-xl` `--weight-semibold` `--tracking-tight`, optional delta as a status badge. No colored left borders.
- **Table** (`.table-container`): inside a card, full width, `overflow-x: auto`. Header row `--color-surface-subtle`, `--text-xs` uppercase `--tracking-wide` muted. Rows `--text-sm`, padding `--space-3` `--space-4`, 1px `--color-border` dividers, hover `--color-surface-hover`. Numbers right-aligned with `font-variant-numeric: tabular-nums`. Anything with a click handler gets `cursor: pointer` and a hover state.
- **Badge** (`.badge` + a status modifier class such as `.badge.success`, `.badge.low-stock`): `--radius-full`, `--text-xs` `--weight-medium`, `-text` on `-bg`, padding `--space-0-5` `--space-2`. Every existing modifier maps to one of success, warning, danger, info, or neutral (`--color-surface-subtle` + `--color-text-muted`).
- **Button**: `--control-height`, `--radius-md`, `--text-sm` `--weight-medium`. Primary `--color-accent`/`--color-on-accent`; secondary `--color-surface` + `--color-border-strong`; ghost transparent with hover `--color-surface-hover`. Icon-only buttons are square and carry `aria-label`.
- **Select / input**: `--control-height-sm` in the toolbar, `--control-height` in forms; 1px `--color-border-control`, `--radius-md`, `--color-surface` bg.
- **Modal**: scrim `--color-overlay` at `--z-modal`; panel `--color-surface`, `--radius-lg`, `--shadow-lg`, `max-width: var(--modal-width)` (`--modal-width-wide` for wide tables), `role="dialog"`, `aria-modal="true"`, `tabindex="-1"`. Header (title + lucide `X` close with `aria-label`), scrolling body, optional footer with right-aligned actions. Behavior comes from `composables/useModalDismiss.js`: Esc closes, Tab stays inside, focus returns to the trigger.
- **Charts**: hand-written SVG. Series fills/strokes use `--chart-n` in order; status-meaning series use status tokens; gridlines `--chart-grid`; axis labels `--chart-axis` at `--text-xs`. Set colors with `fill="var(--chart-1)"` or CSS, never hex.
- **Empty/loading states**: centered muted text in the card body, `--space-12` vertical padding; no spinners larger than 20px.

## Theming
- `client/src/composables/useTheme.js` owns the preference (`light` | `dark` | `system`, localStorage `app-theme`) and sets `data-theme` on `<html>`. An inline script in `client/index.html` applies it before first paint.
- Dark values are overrides in `[data-theme='dark']` in `tokens.css`. To add a token, define it in both blocks and add its text/background pairs to the contrast check.

## Accessibility
- WCAG AA: text 4.5:1, UI controls and chart marks 3:1, in both themes.
- Every focusable element shows `box-shadow: var(--focus-ring)` on `:focus-visible`.
- Decorative icons get `aria-hidden="true"`; icon-only controls get an `aria-label` through `t()`.
- Transitions use the motion tokens so reduced-motion users get none.

## i18n
Every user-visible string goes through `t()` with keys in both `client/src/locales/en.js` and `ja.js`, aria-labels included.
