import { format, isToday, isTomorrow, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

export const CURRENCY = 'EUR' // поменяйте на RUB/USD при необходимости

export const money = (n) =>
  new Intl.NumberFormat('ru-RU', { style: 'currency', currency: CURRENCY, maximumFractionDigits: 2 }).format(n)

export const toDate = (v) => (typeof v === 'string' ? parseISO(v) : v)

export function dayLabel(v) {
  const d = toDate(v)
  if (isToday(d)) return 'Сегодня'
  if (isTomorrow(d)) return 'Завтра'
  return format(d, 'd MMMM, EEEE', { locale: ru })
}

export const timeLabel = (v) => format(toDate(v), 'HH:mm')
export const shortDate = (v) => format(toDate(v), 'd MMM', { locale: ru })
export const todayISO = () => format(new Date(), 'yyyy-MM-dd')
export const fullToday = () => format(new Date(), 'EEEE, d MMMM', { locale: ru })
