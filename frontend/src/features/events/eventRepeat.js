import { eventInstant, moscowDateKey } from '../../lib/format'

export const WEEKDAYS = [
  { id: 0, label: 'Пн' },
  { id: 1, label: 'Вт' },
  { id: 2, label: 'Ср' },
  { id: 3, label: 'Чт' },
  { id: 4, label: 'Пт' },
  { id: 5, label: 'Сб' },
  { id: 6, label: 'Вс' },
]

export const REPEAT_OPTIONS = [
  { id: 'none', label: 'Не повторяется' },
  { id: 'daily', label: 'Каждый день' },
  { id: 'weekdays', label: 'По дням недели' },
  { id: 'monthly', label: 'Каждый месяц' },
  { id: 'yearly', label: 'Каждый год' },
]

export function emptyRepeat() {
  return {
    repeat: 'none',
    repeat_weekdays: [],
    repeat_until: '',
  }
}

function startInstant(value) {
  if (!value) return null
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) {
    const local = new Date(value)
    return Number.isNaN(local.getTime()) ? null : local
  }
  return eventInstant(value)
}

export function weekdayFromLocalInput(value) {
  const date = startInstant(value)
  if (!date) return 0
  const key = moscowDateKey(date)
  const [year, month, day] = key.split('-').map(Number)
  const utc = new Date(Date.UTC(year, month - 1, day))
  const js = utc.getUTCDay()
  return js === 0 ? 6 : js - 1
}

export function dateFromLocalInput(value) {
  const date = startInstant(value)
  if (!date) return value ? String(value).slice(0, 10) : ''
  return moscowDateKey(date)
}

export function repeatFrom(source) {
  return {
    repeat: source?.repeat || 'none',
    repeat_weekdays: Array.isArray(source?.repeat_weekdays) ? [...source.repeat_weekdays] : [],
    repeat_until: source?.repeat_until || '',
  }
}

export function repeatPayload(value) {
  const repeat = value?.repeat || 'none'
  return {
    repeat,
    repeat_weekdays: repeat === 'weekdays' ? [...(value.repeat_weekdays ?? [])] : [],
    repeat_until: repeat !== 'none' && value.repeat_until ? value.repeat_until : null,
  }
}

export function repeatLabel(event) {
  const repeat = event?.repeat || 'none'
  if (repeat === 'none') return null
  let label = REPEAT_OPTIONS.find((item) => item.id === repeat)?.label ?? 'Повтор'
  if (repeat === 'weekdays') {
    const days = (event.repeat_weekdays ?? [])
      .map((id) => WEEKDAYS.find((day) => day.id === id)?.label)
      .filter(Boolean)
    label = days.length ? days.join(', ') : 'По дням недели'
  }
  if (event.repeat_until) {
    const [year, month, day] = String(event.repeat_until).slice(0, 10).split('-')
    if (year && month && day) label += ` · до ${day}.${month}.${year}`
  }
  return label
}
