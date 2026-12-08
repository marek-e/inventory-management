#!/usr/bin/env node
// Structural inventory of Vue SFCs: per-file metrics, heuristic flags, dead-code
// leads, and cross-file duplicated blocks. Read-only; prints Markdown to stdout.
//
// Usage: node vue-inventory.mjs [path ...] [options]   (files or dirs; default: client/src)
//   --focus <path>   scan everything given, but report only on files under <path>
//                    (duplication still compares the focus against all scanned files)
//   --min-dup <n>    minimum duplicated run length in meaningful lines (default 8)
//   --top <n>        max pairwise duplicate blocks to list (default 10)

import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs'
import { join, relative, extname, resolve } from 'node:path'

const args = process.argv.slice(2)
const take = name => {
  const i = args.indexOf(name)
  if (i === -1) return undefined
  const v = args[i + 1]
  args.splice(i, 2)
  return v
}
const num = (v, d) => (Number.isFinite(Number(v)) && v !== undefined ? Number(v) : d)
const FOCUS = take('--focus')
const MIN_DUP = num(take('--min-dup'), 8)
const TOP = num(take('--top'), 10)
const WINDOW = 4
const roots = args.length ? args : ['client/src']
const cwd = process.cwd()
const focusAbs = FOCUS && resolve(FOCUS)
const inFocus = rel => !focusAbs || resolve(rel) === focusAbs || resolve(rel).startsWith(focusAbs + '/')

function collect(p, out) {
  if (!existsSync(p)) { console.error(`skip: ${p} not found`); return }
  const s = statSync(p)
  if (s.isDirectory()) {
    for (const e of readdirSync(p)) {
      if (e === 'node_modules' || e.startsWith('.')) continue
      collect(join(p, e), out)
    }
  } else if (['.vue', '.js', '.ts'].includes(extname(p))) {
    out.push(p)
  }
}
const files = []
roots.forEach(r => collect(r, files))
if (!files.length) { console.log('No .vue/.js/.ts files found.'); process.exit(0) }
if (FOCUS && !files.some(f => inFocus(relative(cwd, f)))) {
  console.log(`--focus ${FOCUS} matches none of the scanned files; scan a folder that contains it.`)
  process.exit(1)
}

// ---- per-file analysis -----------------------------------------------------

function sections(lines) {
  // Top-level template/script/style blocks, 1-based inclusive line ranges.
  const out = []
  let cur = null
  lines.forEach((l, i) => {
    const open = l.match(/^<(template|script|style)\b/)
    if (open && !cur) cur = { kind: open[1], start: i + 1, attrs: l }
    if (cur && new RegExp(`^</${cur.kind}>`).test(l)) { cur.end = i + 1; out.push(cur); cur = null }
  })
  return out
}

const count = (text, re) => (text.match(re) || []).length
const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const word = (name, text) => new RegExp(`(^|[^\\w$-])${escapeRe(name)}([^\\w$-]|$)`).test(text)

// Keys of the last `return { ... }` inside setup(): what the template can see.
function setupReturnKeys(script) {
  const at = script.lastIndexOf('return {')
  if (at === -1) return []
  let depth = 0, end = at
  for (let i = script.indexOf('{', at); i < script.length; i++) {
    if (script[i] === '{') depth++
    else if (script[i] === '}' && --depth === 0) { end = i; break }
  }
  const body = script.slice(script.indexOf('{', at) + 1, end)
  return body.split(/,|\n/).map(s => s.trim()).filter(Boolean)
    .map(s => (s.match(/^(?:\.\.\.)?([A-Za-z_$][\w$]*)/) || [])[1]).filter(Boolean)
}

// Classes in scoped CSS not referenced by the template or script; returns {names, lines}.
function unusedClasses(lines, styleSecs, tpl, script) {
  const haystack = tpl + '\n' + script
  const dynPrefixes = [...haystack.matchAll(/([A-Za-z][\w-]*-)\$\{|['"`]([A-Za-z][\w-]*-)['"`]\s*\+/g)].map(m => m[1] || m[2])
  // `.badge.high` with a `:class` binding in the template: the modifier is likely set from data.
  const hasDynClass = /:class=/.test(tpl)
  const modifierOf = new Map() // modifier -> base classes it is chained to
  for (const sec of styleSecs) {
    for (const m of lines.slice(sec.start, sec.end).join('\n').matchAll(/\.([A-Za-z_][\w-]*)((?:\.[A-Za-z_][\w-]*)+)/g)) {
      for (const mod of m[2].split('.').filter(Boolean)) modifierOf.set(mod, [...(modifierOf.get(mod) || []), m[1]])
    }
  }
  const isUsed = c =>
    word(c, haystack) ||
    (hasDynClass && (modifierOf.get(c) || []).some(b => word(b, haystack))) ||
    dynPrefixes.some(p => c.startsWith(p)) ||
    /-(enter|leave)(-active|-from|-to)?$/.test(c) || /^router-link/.test(c)
  const unused = new Set()
  let deadLines = 0
  for (const sec of styleSecs.filter(s => /scoped/.test(s.attrs))) {
    let sel = null, start = 0, depth = 0, allDead = false
    for (let n = sec.start; n < sec.end - 1; n++) {
      const l = lines[n]
      if (depth === 0 && /\{\s*$/.test(l) && !l.trim().startsWith('@')) {
        sel = (sel ? sel + ' ' : '') + l.replace(/\{\s*$/, '')
        const classes = [...sel.matchAll(/\.([A-Za-z_][\w-]*)/g)].map(m => m[1])
        const dead = classes.filter(c => !isUsed(c))
        dead.forEach(c => unused.add(c))
        // A rule is dead when every comma-separated selector contains an unused class.
        allDead = classes.length > 0 && sel.split(',').every(part =>
          [...part.matchAll(/\.([A-Za-z_][\w-]*)/g)].some(m => !isUsed(m[1])))
        start = n; depth = 1; sel = null
      } else if (depth === 0 && /,\s*$/.test(l) && !/;/.test(l)) {
        sel = (sel ? sel + ' ' : '') + l
      } else if (depth > 0) {
        depth += count(l, /\{/g) - count(l, /\}/g)
        if (depth === 0 && allDead) deadLines += n - start + 1
      }
    }
  }
  return { names: [...unused], lines: deadLines }
}

function analyze(file) {
  const text = readFileSync(file, 'utf8')
  const lines = text.replace(/\n$/, '').split('\n')
  const rel = relative(cwd, file)
  const isVue = file.endsWith('.vue')
  const secs = isVue ? sections(lines) : [{ kind: 'script', start: 1, end: lines.length, attrs: '' }]
  const span = k => secs.filter(s => s.kind === k).reduce((n, s) => n + (s.end - s.start + 1), 0)
  const slice = k => secs.filter(s => s.kind === k).map(s => lines.slice(s.start - 1, s.end).join('\n')).join('\n')
  const tpl = slice('template')
  const script = slice('script')
  const scriptTag = secs.find(s => s.kind === 'script')?.attrs || ''
  const style = isVue
    ? (scriptTag.includes('setup') ? 'script setup' : /setup\s*\(/.test(script) ? 'options+setup()' : script ? 'options' : 'none')
    : 'module'

  const flags = []
  const at = (re, msg) => lines.forEach((l, i) => { if (re.test(l)) flags.push(`${rel}:${i + 1} ${msg}`) })
  const dead = []
  if (isVue) {
    at(/v-for="\(\s*\w+\s*,\s*(index|idx|i)\s*\)[^"]*"[^>]*:key="(index|idx|i)"/, 'v-for keyed by index')
    at(/v-for=[^>]*v-if=|v-if=[^>]*v-for=/, 'v-if on same element as v-for')
    const tplSec = secs.find(s => s.kind === 'template')
    const inTpl = i => tplSec && i + 1 >= tplSec.start && i + 1 <= tplSec.end
    lines.forEach((l, i) => {
      if (inTpl(i) && /v-for=/.test(l) && !/:key=|v-bind:key=/.test(lines.slice(i, i + 4).join(' ').split('>')[0])) {
        flags.push(`${rel}:${i + 1} v-for without :key`)
      }
    })
    // Calls that derive data (filter/sort/aggregate) re-run every render; cheap formatters don't matter.
    const DERIVE = /^(get|calc|calculate|compute|filter|sort|count|sum|total|find|group|build)[A-Z]/
    const derived = new Map()
    lines.forEach((l, i) => {
      if (!inTpl(i)) return
      if (/v-for="[^"]*\b(in|of)\s+[\w.]+\s*\(|v-for="[^"]*\.(filter|map|sort|slice|reverse)\(/.test(l)) {
        flags.push(`${rel}:${i + 1} v-for iterates a function call / array method result (recomputed every render)`)
      }
      for (const m of l.matchAll(/(?:\{\{|=")[^}"]*?\b([a-zA-Z_]\w*)\(/g)) {
        if (DERIVE.test(m[1])) derived.set(m[1], [...(derived.get(m[1]) || []), i + 1])
      }
    })
    for (const [name, ls] of derived) flags.push(`${rel}:${ls[0]} template calls ${name}() ${ls.length}× (lines ${ls.join(', ')}); a computed helps only if it aggregates data`)
    if (count(tpl, /<svg\b/g) >= 5) flags.push(`${rel} ${count(tpl, /<svg\b/g)} inline <svg> blocks in template`)

    // Dead-code leads
    if (style === 'options+setup()') {
      const unusedReturns = setupReturnKeys(script).filter(k => !word(k, tpl))
      if (unusedReturns.length) dead.push(`${rel}: returned from setup() but not used in template: ${unusedReturns.join(', ')} (may still be used inside the script)`)
    } else if (style === 'script setup') {
      const decl = [...script.matchAll(/^(?:const|let|function)\s+([A-Za-z_$][\w$]*)(?!\s*=\s*define)/gm)].map(m => m[1])
      const unused = decl.filter(n => !word(n, tpl) && count(script, new RegExp(`\\b${escapeRe(n)}\\b`, 'g')) === 1)
      if (unused.length) dead.push(`${rel}: top-level bindings used nowhere: ${unused.join(', ')}`)
    }
    const uc = unusedClasses(lines, secs.filter(s => s.kind === 'style'), tpl, script)
    if (uc.names.length) {
      const shown = uc.names.slice(0, 20).map(c => '.' + c).join(' ')
      dead.push(`${rel}: ${uc.names.length} scoped CSS classes not referenced in template/script (~${uc.lines} lines in fully dead rules): ${shown}${uc.names.length > 20 ? ' …' : ''}`)
    }
  }
  at(/deep:\s*true/, 'deep watcher')
  at(/JSON\.parse\(\s*JSON\.stringify/, 'JSON deep clone')
  // Only flag sorts on a named receiver; `).sort(` / `].sort(` act on a fresh array.
  at(/[\w$]\.(sort|reverse|splice)\(/, 'in-place array mutation on a named array (check it is not reactive/computed)')

  return {
    rel, isVue, lines: lines.length,
    template: span('template'), script: span('script'), styleLines: span('style'),
    style,
    refs: count(script, /\bref\(/g), reactive: count(script, /\breactive\(/g),
    computed: count(script, /\bcomputed\(/g), watch: count(script, /\bwatch(Effect)?\(/g),
    vfor: count(tpl, /v-for=/g),
    imports: [...script.matchAll(/from\s+['"](\.[^'"]+)['"]/g)].map(m => m[1].replace(/^.*\//, '')),
    flags, dead, lineArr: lines,
  }
}

const results = files.map(analyze)
const shown = results.filter(r => inFocus(r.rel))

// ---- duplication -----------------------------------------------------------

const TRIVIAL = /^(<\/?[\w-]+>|[{}()[\];,]+|\)\s*[,;]?|\}\s*[,;)]*|<\/?template>|<\/?script.*>|<\/?style.*>|\/\/.*|\/\*.*|\*.*|<!--.*-->|import .*|export default \{|)$/
const norm = new Map(results.map(r => {
  const out = []
  r.lineArr.forEach((l, i) => {
    const n = l.trim().replace(/\s+/g, ' ')
    if (n.length >= 6 && !TRIVIAL.test(n)) out.push({ n, line: i + 1 })
  })
  return [r.rel, out]
}))
const index = new Map()
for (const [rel, nl] of norm) {
  for (let i = 0; i + WINDOW <= nl.length; i++) {
    const key = nl.slice(i, i + WINDOW).map(x => x.n).join('\n')
    if (!index.has(key)) index.set(key, [])
    index.get(key).push([rel, i])
  }
}
const pairHits = new Map()
for (const hits of index.values()) {
  if (hits.length < 2 || hits.length > 12) continue
  for (let x = 0; x < hits.length; x++) for (let y = x + 1; y < hits.length; y++) {
    let [a, ia] = hits[x], [b, ib] = hits[y]
    if (a === b) continue
    if (a > b) [a, ia, b, ib] = [b, ib, a, ia]
    const k = `${a}|${b}`
    if (!pairHits.has(k)) pairHits.set(k, [])
    pairHits.get(k).push([ia, ib])
  }
}
let blocks = []
for (const [k, hs] of pairHits) {
  const [a, b] = k.split('|')
  if (!inFocus(a) && !inFocus(b)) continue
  const set = new Set(hs.map(([i, j]) => `${i},${j}`))
  for (const [i, j] of hs) {
    if (set.has(`${i - 1},${j - 1}`)) continue
    let len = 0
    while (set.has(`${i + len},${j + len}`)) len++
    const na = norm.get(a), nb = norm.get(b)
    const n = len + WINDOW - 1
    if (n < MIN_DUP) continue
    blocks.push({
      a: `${a}:${na[i].line}-${na[i + n - 1].line}`, b: `${b}:${nb[j].line}-${nb[j + n - 1].line}`,
      lines: n, sample: na[i].n.slice(0, 70),
    })
  }
}
blocks.sort((x, y) => y.lines - x.lines)
const seenPair = new Map()
const range = r => r.split(':').pop().split('-').map(Number)
const overlaps = (r1, r2) => { const [a1, b1] = range(r1), [a2, b2] = range(r2); return a1 <= b2 && a2 <= b1 }
blocks = blocks.filter(b => {
  const k = b.a.split(':')[0] + '|' + b.b.split(':')[0]
  const prev = seenPair.get(k) || []
  if (prev.some(p => overlaps(p.a, b.a) || overlaps(p.b, b.b))) return false
  seenPair.set(k, [...prev, b])
  return true
})
const shared = new Map()
for (const bl of blocks) {
  if (!shared.has(bl.sample)) shared.set(bl.sample, { files: new Set(), max: 0 })
  const g = shared.get(bl.sample)
  g.files.add(bl.a.split(':')[0]).add(bl.b.split(':')[0])
  g.max = Math.max(g.max, bl.lines)
}

// ---- output ----------------------------------------------------------------

const base = f => f.replace(/^.*\//, '')
const out = []
out.push(`# Vue inventory: ${results.length} files scanned under ${roots.join(', ')}${FOCUS ? `; report focused on ${FOCUS}` : ''}`, '')
out.push('## Files', '', '| file | lines | tpl | script | style | api | ref | computed | watch | v-for |', '|---|---:|---:|---:|---:|---|---:|---:|---:|---:|')
for (const r of [...shown].sort((x, y) => y.lines - x.lines)) {
  out.push(`| ${r.rel} | ${r.lines} | ${r.template} | ${r.script} | ${r.styleLines} | ${r.style} | ${r.refs + r.reactive} | ${r.computed} | ${r.watch} | ${r.vfor} |`)
}
const styles = results.filter(r => r.isVue).reduce((m, r) => (m[r.style] = (m[r.style] || 0) + 1, m), {})
out.push('', `Script styles across all scanned files: ${Object.entries(styles).map(([k, v]) => `${k} ×${v}`).join(', ')}`)

const usage = {}
results.forEach(r => r.imports.forEach(i => (usage[i] ||= []).push(base(r.rel))))
out.push('', '## Local imports (who uses what)', '')
const focusNames = new Set(shown.map(r => base(r.rel)))
Object.entries(usage)
  .filter(([m, us]) => !FOCUS || us.length > 1 || us.some(u => focusNames.has(u)) || focusNames.has(m))
  .sort((a, b) => b[1].length - a[1].length)
  .forEach(([m, us]) => out.push(`- ${m} ← ${us.length}: ${us.join(', ')}`))

out.push('', '## Heuristic flags (leads: verify each before reporting)', '')
const allFlags = shown.flatMap(r => r.flags)
if (!allFlags.length) out.push('- none')
allFlags.slice(0, 80).forEach(f => out.push(`- ${f}`))
if (allFlags.length > 80) out.push(`- … ${allFlags.length - 80} more`)

out.push('', '## Dead-code leads (grep before reporting; classes may be set from parent or global code)', '')
const allDead = shown.flatMap(r => r.dead)
if (!allDead.length) out.push('- none')
allDead.forEach(d => out.push(`- ${d}`))

out.push('', `## Duplication (runs of ≥${MIN_DUP} meaningful lines${FOCUS ? ', involving the focus' : ''})`, '')
const wide = [...shared.entries()].filter(([, g]) => g.files.size >= 3)
  .sort((x, y) => y[1].files.size * y[1].max - x[1].files.size * x[1].max)
out.push('### Repeated in 3+ files (first line of block, longest run)', '')
if (!wide.length) out.push('- none')
wide.slice(0, 15).forEach(([k, g]) => out.push(`- ${g.files.size} files, up to ${g.max} lines: \`${k}\` — ${[...g.files].map(base).join(', ')}`))
out.push('', `### Longest pairwise matches (top ${TOP})`, '')
if (!blocks.length) out.push('- none')
blocks.slice(0, TOP).forEach(b => out.push(`- ${b.lines} lines: ${b.a} ≈ ${b.b} — \`${b.sample}\``))
console.log(out.join('\n'))
