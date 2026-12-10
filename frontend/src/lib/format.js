import { format, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

export const CURRENCY = 'RUB'

export const money = (n) => {
  const num = Number(n)
  if (!Number.isFinite(num)) return '—'
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: CURRENCY,
    maximumFractionDigits: 2,
  }).format(num)
}

/** Компактная сумма для узких карточек (без копеек). */
export const moneyCompact = (n) => {
  const num = Number(n)
  if (!Number.isFinite(num)) return '—'
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: CURRENCY,
    maximumFractionDigits: 0,
  }).format(num)
}

export const toDate = (v) => {
  if (v == null || v === '') return null
  try {
    return typeof v === 'string' ? parseISO(v) : v
  } catch {
    return null
  }
}

const MOSCOW_TZ = 'Europe/Moscow'

function hasZone(value) {
  return /(?:z|[+-]\d{2}:?\d{2})$/i.test(value.trim())
}

/** События в базе — UTC. Строка без пояса считается UTC. */
export function eventInstant(v) {
  if (v == null || v === '') return null
  try {
    const raw = typeof v === 'string' && !hasZone(v) ? `${v.trim()}Z` : v
    const d = typeof raw === 'string' ? parseISO(raw) : raw
    if (!d || Number.isNaN(d.getTime())) return null
    return d
  } catch {
    return null
  }
}

export function moscowDateKey(date) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: MOSCOW_TZ,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date)
}

function shiftDateKey(key, days) {
  const [year, month, day] = key.split('-').map(Number)
  const next = new Date(Date.UTC(year, month - 1, day + days))
  const y = next.getUTCFullYear()
  const m = String(next.getUTCMonth() + 1).padStart(2, '0')
  const d = String(next.getUTCDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function moscowPart(date, type) {
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: MOSCOW_TZ,
    day: 'numeric',
    month: 'long',
    weekday: 'long',
  })
    .formatToParts(date)
    .find((part) => part.type === type)?.value
}

export function dayLabel(v) {
  const d = eventInstant(v)
  if (!d) return '—'
  const key = moscowDateKey(d)
  const today = moscowDateKey(new Date())
  if (key === today) return 'Сегодня'
  if (key === shiftDateKey(today, 1)) return 'Завтра'
  return `${moscowPart(d, 'day')} ${moscowPart(d, 'month')}, ${moscowPart(d, 'weekday')}`
}

export const timeLabel = (v) => {
  const d = eventInstant(v)
  if (!d) return '—'
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: MOSCOW_TZ,
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).format(d)
}
export const shortDate = (v) => {
  const d = toDate(v)
  if (!d || Number.isNaN(d.getTime())) return '—'
  return format(d, 'd MMM', { locale: ru })
}
export const todayISO = () => format(new Date(), 'yyyy-MM-dd')
export const fullToday = () => format(new Date(), 'EEEE, d MMMM', { locale: ru })

/** Часы:минуты:секунды в часовом поясе Москвы (24ч). */
export function formatMoscowTime(date = new Date()) {
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: MOSCOW_TZ,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).format(date)
}
