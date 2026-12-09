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

/** Минуты до времени HH:mm сегодня (отрицательные — уже прошло). */
export function minutesUntilTime(timeStr, now = new Date()) {
  if (!timeStr || !/^\d{1,2}:\d{2}$/.test(timeStr)) return null
  const [h, m] = timeStr.split(':').map(Number)
  const at = new Date(now)
  at.setHours(h, m, 0, 0)
  return (at.getTime() - now.getTime()) / 60_000
}

function nearestByTime(slots) {
  const pending = (slots ?? []).filter((s) => s && !s.done && s.time)
  if (!pending.length) return null

  const now = new Date()
  const upcoming = pending
    .map((slot) => ({ slot, mins: minutesUntilTime(slot.time, now) }))
    .filter((x) => x.mins != null && x.mins >= 0)
    .sort((a, b) => a.mins - b.mins)

  if (upcoming.length) {
    return { time: upcoming[0].slot.time, slot: upcoming[0].slot, overdue: false }
  }

  const overdue = pending
    .map((slot) => ({ slot, mins: minutesUntilTime(slot.time, now) }))
    .filter((x) => x.mins != null && x.mins < 0)
    .sort((a, b) => b.mins - a.mins)

  if (overdue.length) {
    return { time: overdue[0].slot.time, slot: overdue[0].slot, overdue: true }
  }

  return null
}

function nearestProcedure(proceduresToday) {
  const pending = (proceduresToday ?? []).filter((p) => p && !p.done && p.time)
  if (!pending.length) return null

  const hit = nearestByTime(pending.map((p) => ({ ...p, done: false })))
  if (!hit) return null
  const proc = pending.find((p) => p.time === hit.time) ?? hit.slot
  return {
    time: proc.time,
    title: proc.title,
    procedure: proc,
    overdue: hit.overdue,
  }
}

/**
 * Ближайшее дело по питомцу: сначала кормление, затем прогулка, затем процедура.
 */
export function pickNextPetCare(home) {
  if (!home) return null

  const feeding = nearestByTime(home.feeding_slots)
  if (feeding) {
    return {
      kind: 'feeding',
      time: feeding.time,
      overdue: feeding.overdue,
      hint: formatSlotFeeding(feeding.slot),
    }
  }

  const walk = nearestByTime(home.walk_slots)
  if (walk) {
    return {
      kind: 'walk',
      time: walk.time,
      overdue: walk.overdue,
      hint: formatSlotWalk(walk.slot),
    }
  }

  const procedure = nearestProcedure(home.procedures_today)
  if (procedure) {
    return {
      kind: 'procedure',
      time: procedure.time,
      overdue: procedure.overdue,
      hint: procedure.title,
    }
  }

  return null
}

export function procedureWeekdaysLabel(proc) {
  if (proc.schedule_type === 'daily') return 'Каждый день'
  const days = (proc.weekdays ?? [])
    .map((d) => WEEKDAYS.find((w) => w.id === d)?.label)
    .filter(Boolean)
  return days.length ? days.join(', ') : 'По дням недели'
}