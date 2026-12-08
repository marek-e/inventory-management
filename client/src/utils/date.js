// Date helpers shared by every view.
//
// The API sends calendar dates ("2025-11-30") and local timestamps without an
// offset ("2025-11-30T16:15:00"). new Date("2025-11-30") reads a calendar date
// as UTC midnight, which is the previous day west of UTC, so calendar dates are
// built as local dates here instead.

const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/
const BCP47 = { en: 'en-US', ja: 'ja-JP' }
const formatters = new Map()

// Returns a Date, or null when the value is missing or unparseable.
export function parseLocalDate(value) {
  if (!value) return null
  if (value instanceof Date) return isNaN(value.getTime()) ? null : value
  const match = DATE_ONLY.exec(value)
  const date = match
    ? new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
    : new Date(value)
  return isNaN(date.getTime()) ? null : date
}

// "YYYY-MM" taken from the string itself, so no timezone can move an order
// into the neighbouring month. Falls back to the local month of a Date.
export function monthKey(value) {
  if (typeof value === 'string' && /^\d{4}-\d{2}/.test(value)) return value.slice(0, 7)
  const date = parseLocalDate(value)
  if (!date) return null
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
}

// Intl.DateTimeFormat is expensive to build; reuse one per locale + options.
function getFormatter(locale, options) {
  const key = `${locale}|${JSON.stringify(options)}`
  let formatter = formatters.get(key)
  if (!formatter) {
    formatter = new Intl.DateTimeFormat(BCP47[locale] || locale, options)
    formatters.set(key, formatter)
  }
  return formatter
}

export const DATE_SHORT = { year: 'numeric', month: 'short', day: 'numeric' }
export const DATE_NUMERIC = { year: 'numeric', month: '2-digit', day: '2-digit' }

// Formats a date for the given app locale ('en' | 'ja'). Returns `fallback`
// for missing or invalid input so templates never show "Invalid Date".
export function formatDate(value, locale = 'en', options = DATE_SHORT, fallback = '') {
  const date = parseLocalDate(value)
  return date ? getFormatter(locale, options).format(date) : fallback
}

// Whole days from local today to the given date (negative when past).
export function daysFromToday(value) {
  const date = parseLocalDate(value)
  if (!date) return null
  const day = new Date(date.getFullYear(), date.getMonth(), date.getDate())
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return Math.round((day - today) / 86400000)
}
