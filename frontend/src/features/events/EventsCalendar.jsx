import {
  addMonths,
  eachDayOfInterval,
  endOfMonth,
  endOfWeek,
  format,
  isSameMonth,
  isToday,
  startOfMonth,
  startOfWeek,
} from 'date-fns'
import { ru } from 'date-fns/locale'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { eventInstant, moscowDateKey } from '../../lib/format'
import { eventColorCss } from './eventColors'

const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

export default function EventsCalendar({
  month,
  onMonthChange,
  selectedDay,
  onSelectDay,
  events,
}) {
  const monthStart = startOfMonth(month)
  const gridStart = startOfWeek(monthStart, { weekStartsOn: 1 })
  const gridEnd = endOfWeek(endOfMonth(month), { weekStartsOn: 1 })
  const days = eachDayOfInterval({ start: gridStart, end: gridEnd })

  const byDay = events.reduce((acc, ev) => {
    const instant = eventInstant(ev.starts_at)
    const key = instant ? moscowDateKey(instant) : null
    if (!key) return acc
    ;(acc[key] ||= []).push(ev)
    return acc
  }, {})

  const selectedKey = selectedDay ? format(selectedDay, 'yyyy-MM-dd') : null

  return (
    <div className="ev-cal">
      <div className="ev-cal__head">
        <button
          type="button"
          className="icon-btn"
          aria-label="Предыдущий месяц"
          onClick={() => onMonthChange(addMonths(month, -1))}
        >
          <ChevronLeft size={20} />
        </button>
        <h2 className="ev-cal__title">{format(month, 'LLLL yyyy', { locale: ru })}</h2>
        <button
          type="button"
          className="icon-btn"
          aria-label="Следующий месяц"
          onClick={() => onMonthChange(addMonths(month, 1))}
        >
          <ChevronRight size={20} />
        </button>
      </div>

      <div className="ev-cal__weekdays" aria-hidden>
        {WEEKDAYS.map((d) => (
          <span key={d}>{d}</span>
        ))}
      </div>

      <div className="ev-cal__grid" role="grid" aria-label="Календарь событий">
        {days.map((day) => {
          const key = format(day, 'yyyy-MM-dd')
          const dayEvents = byDay[key] ?? []
          const outside = !isSameMonth(day, month)
          const selected = selectedKey === key
          return (
            <button
              key={key}
              type="button"
              role="gridcell"
              className={[
                'ev-cal__day',
                outside && 'ev-cal__day--outside',
                isToday(day) && 'ev-cal__day--today',
                selected && 'ev-cal__day--selected',
              ]
                .filter(Boolean)
                .join(' ')}
              onClick={() => onSelectDay(day)}
              aria-label={format(day, 'd MMMM yyyy', { locale: ru })}
              aria-selected={selected}
            >
              <span className="ev-cal__num">{format(day, 'd')}</span>
              {dayEvents.length > 0 && (
                <span className="ev-cal__dots">
                  {dayEvents.slice(0, 4).map((ev) => (
                    <span
                      key={`${ev.id}-${ev.starts_at}`}
                      className="ev-cal__dot"
                      style={{ background: eventColorCss(ev.color) }}
                      title={ev.title}
                    />
                  ))}
                </span>
              )}
            </button>
          )
        })}
      </div>
    </div>
  )
}

export function dayEventsFor(events, day) {
  if (!day) return []
  const target = format(day, 'yyyy-MM-dd')
  return events.filter((ev) => {
    const instant = eventInstant(ev.starts_at)
    return instant != null && moscowDateKey(instant) === target
  })
}