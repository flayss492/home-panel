export const WEEKDAYS = [
  { id: 0, label: 'Пн' },
  { id: 1, label: 'Вт' },
  { id: 2, label: 'Ср' },
  { id: 3, label: 'Чт' },
  { id: 4, label: 'Пт' },
  { id: 5, label: 'Сб' },
  { id: 6, label: 'Вс' },
]

export function defaultFeedingSlots(count, grams = 150) {
  const n = Math.max(1, Math.min(Number(count) || 1, 12))
  const g = Number(grams) > 0 ? Number(grams) : 150
  const step = n > 1 ? 12 / n : 0
  return Array.from({ length: n }, (_, i) => {
    const h = 8 + Math.floor(step * i)
    const m = n > 1 ? Math.round((step * i % 1) * 60) : 0
    return { time: `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`, grams: g }
  })
}

export function defaultWalkSlots(count) {
  const n = Math.max(0, Math.min(Number(count) || 0, 12))
  const presets = [
    { time: '07:30', duration_min: 30 },
    { time: '13:00', duration_min: 20 },
    { time: '18:30', duration_min: 40 },
    { time: '22:00', duration_min: 15 },
  ]
  return Array.from({ length: n }, (_, i) => ({ ...presets[i % presets.length] }))
}

export function resizeFeedingSlots(prev, count, portionG) {
  const n = Math.max(1, Math.min(Number(count) || 1, 12))
  const base = Array.isArray(prev) ? [...prev] : []
  if (base.length === n) return base
  if (base.length > n) return base.slice(0, n)
  const defaults = defaultFeedingSlots(n, portionG)
  return [...base, ...defaults.slice(base.length)]
}

export function resizeWalkSlots(prev, count) {
  const n = Math.max(0, Math.min(Number(count) || 0, 12))
  const base = Array.isArray(prev) ? [...prev] : []
  if (base.length === n) return base
  if (base.length > n) return base.slice(0, n)
  const defaults = defaultWalkSlots(n)
  return [...base, ...defaults.slice(base.length)]
}

export function formatSlotWalk(slot) {
  if (!slot?.duration_min) return slot?.time ?? ''
  return `${slot.time} · ${slot.duration_min} мин`
}

export function formatSlotFeeding(slot) {
  if (!slot?.grams) return slot?.time ?? ''
  return `${slot.time} · ${Math.round(Number(slot.grams))} г`
}

export function procedureWeekdaysLabel(proc) {
  if (proc.schedule_type === 'daily') return 'Каждый день'
  const days = (proc.weekdays ?? [])
    .map((d) => WEEKDAYS.find((w) => w.id === d)?.label)
    .filter(Boolean)
  return days.length ? days.join(', ') : 'По дням недели'
}