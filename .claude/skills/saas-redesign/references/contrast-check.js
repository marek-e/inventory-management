// Paste as the `function` argument of mcp__playwright__browser_evaluate.
// Reads the live token values for the current data-theme, then sweeps the rendered DOM.
// Green = `failures`, `missing` and `renderedFailures` are all empty.
// Add a pair here whenever a component puts a token on a background not listed.
() => {
  const PAIRS = [
    // [foreground, background, minimum]
    ['--color-text', '--color-bg', 4.5],
    ['--color-text', '--color-surface', 4.5],
    ['--color-text', '--color-surface-subtle', 4.5],
    ['--color-text-muted', '--color-bg', 4.5],
    ['--color-text-muted', '--color-surface', 4.5],
    ['--color-text-muted', '--color-surface-subtle', 4.5],
    ['--color-text-subtle', '--color-surface', 4.5],
    ['--color-accent-text', '--color-surface', 4.5],
    ['--color-accent-text', '--color-accent-subtle', 4.5],
    ['--color-on-accent', '--color-accent', 4.5],
    ['--color-success-text', '--color-success-bg', 4.5],
    ['--color-warning-text', '--color-warning-bg', 4.5],
    ['--color-danger-text', '--color-danger-bg', 4.5],
    ['--color-info-text', '--color-info-bg', 4.5],
    ['--color-border-control', '--color-surface', 3],
    ['--color-success', '--color-surface', 3],
    ['--color-warning', '--color-surface', 3],
    ['--color-danger', '--color-surface', 3],
    ['--chart-1', '--color-surface', 3],
    ['--chart-2', '--color-surface', 3],
    ['--chart-3', '--color-surface', 3],
    ['--chart-4', '--color-surface', 3],
    ['--chart-5', '--color-surface', 3],
    ['--chart-6', '--color-surface', 3],
    ['--chart-axis', '--color-surface', 4.5],
  ];
  const style = getComputedStyle(document.documentElement);
  const parse = (v) => {
    v = v.trim();
    if (v.startsWith('#')) {
      const h = v.length === 4 ? [...v.slice(1)].map((c) => c + c).join('') : v.slice(1);
      return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)).concat(1);
    }
    const m = v.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p[3] ?? 1];
  };
  const over = (fg, bg) => fg.slice(0, 3).map((c, i) => c * fg[3] + bg[i] * (1 - fg[3])).concat(1);
  const lum = (c) => {
    const [r, g, b] = c.slice(0, 3).map((x) => {
      x /= 255;
      return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const surface = parse(style.getPropertyValue('--color-surface'));
  const failures = [];
  const missing = [];
  for (const [fgName, bgName, min] of PAIRS) {
    let fg = parse(style.getPropertyValue(fgName));
    let bg = parse(style.getPropertyValue(bgName));
    if (!fg || !bg) { missing.push(!fg ? fgName : bgName); continue; }
    if (bg[3] < 1) bg = over(bg, surface);
    if (fg[3] < 1) fg = over(fg, bg);
    const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
    const ratio = (hi + 0.05) / (lo + 0.05);
    if (ratio < min) failures.push(`${fgName} on ${bgName}: ${ratio.toFixed(2)} < ${min}`);
  }
  // DOM sweep: every visible element with its own text, against the nearest painted background.
  const bgOf = (el) => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const c = parse(getComputedStyle(n).backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] === 1) break; }
    }
    let bg = [255, 255, 255, 1];
    for (const layer of layers.reverse()) bg = over(layer, bg);
    return bg;
  };
  const rendered = [];
  for (const el of document.querySelectorAll('body *')) {
    const ownText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!ownText || !el.getClientRects().length) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || Number(cs.opacity) === 0) continue;
    if (el.closest('[aria-hidden="true"], [inert]')) continue;
    const bg = bgOf(el);
    let fg = parse(cs.color);
    if (!fg) continue;
    if (fg[3] < 1) fg = over(fg, bg);
    const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
    const ratio = (hi + 0.05) / (lo + 0.05);
    const size = parseFloat(cs.fontSize);
    const large = size >= 24 || (size >= 18.66 && Number(cs.fontWeight) >= 700);
    const min = large ? 3 : 4.5;
    if (ratio < min) {
      const name = el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
      rendered.push(`${name} "${el.textContent.trim().slice(0, 30)}": ${ratio.toFixed(2)} < ${min}`);
    }
  }
  return {
    theme: document.documentElement.dataset.theme || 'light',
    failures,
    missing,
    renderedFailures: [...new Set(rendered)].slice(0, 30),
  };
}
