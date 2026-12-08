// Currency helpers. Every amount coming from the API is in USD; pass it through
// these functions with the active currency ('USD' | 'JPY') and never prefix a
// symbol yourself.

// USD to JPY exchange rate (approximate)
const USD_TO_JPY = 150

const CURRENCIES = {
  USD: { symbol: '$', locale: 'en-US', rate: 1 },
  JPY: { symbol: '¥', locale: 'ja-JP', rate: USD_TO_JPY },
}

// Intl.NumberFormat is expensive to build; reuse one per locale + options.
const formatters = new Map()
function getFormatter(locale, options) {
  const key = `${locale}|${JSON.stringify(options)}`
  let formatter = formatters.get(key)
  if (!formatter) {
    formatter = new Intl.NumberFormat(locale, options)
    formatters.set(key, formatter)
  }
  return formatter
}

function resolve(currency) {
  return CURRENCIES[currency] || CURRENCIES.USD
}

function toNumber(amount) {
  const value = Number(amount)
  return Number.isFinite(value) ? value : 0
}

function withSymbol(value, symbol, formatted) {
  return value < 0 ? `-${symbol}${formatted}` : `${symbol}${formatted}`
}

// Converts a USD amount to the given currency (yen are rounded to whole units).
export function convertAmount(amount, currency = 'USD') {
  const value = toNumber(amount)
  if (currency === 'JPY') return Math.round(value * USD_TO_JPY)
  return value
}

// "$1,234" / "¥185,100"
export function formatCurrency(amount, currency = 'USD') {
  return formatCurrencyWithDecimals(amount, currency, 0)
}

// "$1,234.50" / "¥185,175" (yen never show decimals)
export function formatCurrencyWithDecimals(amount, currency = 'USD', decimals = 0) {
  const { symbol, locale } = resolve(currency)
  const value = convertAmount(amount, currency)
  const digits = currency === 'JPY' ? 0 : decimals
  const formatted = getFormatter(locale, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Math.abs(value))
  return withSymbol(value, symbol, formatted)
}

// Short form for chart axes and tight spaces: "$1.4M" / "¥2.1億"
export function formatCurrencyCompact(amount, currency = 'USD') {
  const { symbol, locale } = resolve(currency)
  const value = convertAmount(amount, currency)
  const formatted = getFormatter(locale, {
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(Math.abs(value))
  return withSymbol(value, symbol, formatted)
}
