import { format, isToday, isTomorrow, parseISO } from 'date-fns'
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

export function dayLabel(v) {
  const d = toDate(v)
  if (!d || Number.isNaN(d.getTime())) return '—'
  if (isToday(d)) return 'Сегодня'
  if (isTomorrow(d)) return 'Завтра'
  return format(d, 'd MMMM, EEEE', { locale: ru })
}

export const timeLabel = (v) => {
  const d = toDate(v)
  if (!d || Number.isNaN(d.getTime())) return '—'
  return format(d, 'HH:mm')
}
export const shortDate = (v) => {
  const d = toDate(v)
  if (!d || Number.isNaN(d.getTime())) return '—'
  return format(d, 'd MMM', { locale: ru })
}
export const todayISO = () => format(new Date(), 'yyyy-MM-dd')
export const fullToday = () => format(new Date(), 'EEEE, d MMMM', { locale: ru })

const MOSCOW_TZ = 'Europe/Moscow'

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
