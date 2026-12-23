import { useMemo, useState } from 'react'
import { format, startOfMonth, endOfMonth } from 'date-fns'
import { ru } from 'date-fns/locale'
import { Plus } from 'lucide-react'
import FamilyScopeToggle from '../../components/ui/FamilyScopeToggle'
import PageToolbar from '../../components/ui/PageToolbar'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { events } from './api'
import EventsCalendar, { dayEventsFor } from './EventsCalendar'
import { EVENT_COLORS, eventColorCss } from './eventColors'
import RepeatFields from './RepeatFields'
import { emptyRepeat, repeatFrom, repeatLabel, repeatPayload } from './eventRepeat'
import NotifyFields, { emptyNotify } from '../../components/ui/NotifyFields'
import { Empty, FormFeedback, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { timeLabel, toDate } from '../../lib/format'

function toLocalInputValue(date) {
  if (!date) return ''
  const d = toDate(date) ?? date
  const local = new Date(d.getTime() - d.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 16)
}

function defaultStartsAt(day) {
  const d = new Date(day)
  d.setHours(10, 0, 0, 0)
  return toLocalInputValue(d)
}

function ColorPicker({ value, onChange }) {
  return (
    <div className="events-form__colors" role="radiogroup" aria-label="Цвет события">
      {Object.entries(EVENT_COLORS).map(([key, { label, css }]) => (
        <button
          key={key}
          type="button"
          role="radio"
          aria-checked={value === key}
          aria-label={label}
          className={`events-form__color${value === key ? ' events-form__color--on' : ''}`}
          style={{ '--ev': css }}
          onClick={() => onChange(key)}
        />
      ))}
    </div>
  )
}

export default function EventsPage() {
  const { user, users } = useCurrentUser()
  const [month, setMonth] = useState(() => startOfMonth(new Date()))
  const [selectedDay, setSelectedDay] = useState(() => new Date())
  const [showAllUsers, setShowAllUsers] = useState(false)

  const userNameByChat = useMemo(
    () => Object.fromEntries(users.map((u) => [u.chat_id, u.name])),
    [users],
  )

  const range = useMemo(() => {
    const start = startOfMonth(month)
    const end = endOfMonth(month)
    return {
      from_date: format(start, 'yyyy-MM-dd'),
      to_date: format(end, 'yyyy-MM-dd'),
      all_users: showAllUsers,
    }
  }, [month, showAllUsers])

  const { data: monthEvents = [], isLoading, isError, error, refetch } = events.useList(range)
  const create = events.useCreate()
  const update = events.useUpdate()
  const remove = events.useRemove()

  const dayList = dayEventsFor(monthEvents, selectedDay)

  const [f, setF] = useState(() => ({
    title: '',
    starts_at: defaultStartsAt(new Date()),
    location: '',
    color: 'sky',
    ...emptyNotify(),
    ...emptyRepeat(),
  }))
  const [formError, setFormError] = useState(null)

  const selectDay = (day) => {
    setSelectedDay(day)
    setF((prev) => ({ ...prev, starts_at: defaultStartsAt(day) }))
  }

  const submit = (e) => {
    e.preventDefault()
    const trimmed = f.title.trim()
    if (!trimmed) return
    if (!f.starts_at) {
      setFormError(new Error('Укажите дату и время события.'))
      return
    }
    if (f.repeat === 'weekdays' && !(f.repeat_weekdays ?? []).length) {
      setFormError(new Error('Выберите хотя бы один день недели.'))
      return
    }
    setFormError(null)
    const starts_at = new Date(f.starts_at).toISOString()
    create.mutate(
      {
        title: trimmed,
        starts_at,
        location: f.location.trim() || null,
        color: f.color,
        notify_enabled: f.notify_enabled,
        notify_24h: f.notify_24h,
        notify_1h: f.notify_1h,
        notify_5m: f.notify_5m,
        notify_all: f.notify_all,
        ...repeatPayload(f),
      },
      {
        onSuccess: () =>
          setF((prev) => ({
            ...prev,
            title: '',
            location: '',
            ...emptyNotify(),
            ...emptyRepeat(),
          })),
        onError: (err) => setFormError(err),
      },
    )
  }

  return (
    <div className="events-page">
      <PageHead
        title="События"
        hint="Календарь семьи — нажмите на день, чтобы добавить план"
      >
        <PageToolbar>
          <FamilyScopeToggle
            id="events-all-users"
            showAllUsers={showAllUsers}
            onChange={setShowAllUsers}
          />
        </PageToolbar>
      </PageHead>

      {isLoading ? (
        <Loading>Загружаем календарь…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : (
        <div className="events-layout">
          <EventsCalendar
            month={month}
            onMonthChange={setMonth}
            selectedDay={selectedDay}
            onSelectDay={selectDay}
            events={monthEvents}
          />

          <aside className="events-side" aria-labelledby="events-side-title">
            <h3 id="events-side-title" className="events-side__title">
              {format(selectedDay, 'd MMMM, EEEE', { locale: ru })}
            </h3>

            <form className="events-form" onSubmit={submit} noValidate>
              <input
                value={f.title}
                onChange={(e) => setF({ ...f, title: e.target.value })}
                placeholder="Название события"
                aria-label="Название"
                maxLength={LIMITS.title}
                required
              />
              <input
                type="datetime-local"
                value={f.starts_at}
                onChange={(e) => setF({ ...f, starts_at: e.target.value })}
                aria-label="Дата и время"
                required
              />
              <input
                value={f.location}
                onChange={(e) => setF({ ...f, location: e.target.value })}
                placeholder="Где (необязательно)"
                aria-label="Место"
                maxLength={LIMITS.location}
              />
              <span className="events-form__colors-label">Цвет на календаре</span>
              <ColorPicker value={f.color} onChange={(color) => setF({ ...f, color })} />
              <RepeatFields
                id="event-create-repeat"
                value={f}
                startsAt={f.starts_at}
                disabled={create.isPending}
                onChange={(next) => setF((prev) => ({ ...prev, ...next }))}
              />
              <NotifyFields
                id="event-create-notify"
                value={f}
                onChange={(next) => setF((prev) => ({ ...prev, ...next }))}
                disabled={create.isPending}
                showEveryone
              />
              <button className="btn" type="submit" disabled={create.isPending || !f.title.trim()}>
                <Plus size={16} /> {create.isPending ? 'Добавляем…' : 'Добавить'}
              </button>
            </form>
            <FormFeedback error={formError} />

            {dayList.length === 0 ? (
              <Empty>На этот день событий нет.</Empty>
            ) : (
              <ul className="events-side__list">
                {dayList.map((ev) => {
                  const repeating = (ev.repeat || 'none') !== 'none'
                  const repeatText = repeatLabel(ev)
                  return (
                    <li key={`${ev.id}-${ev.starts_at}`} className="events-side__row events-side__row--stack">
                      <span
                        className="events-side__mark"
                        style={{ background: eventColorCss(ev.color) }}
                        aria-hidden
                      />
                      <div className="events-side__text">
                        <strong>{ev.title}</strong>
                        <span className="events-side__meta">
                          {timeLabel(ev.starts_at)}
                          {ev.location ? ` · ${ev.location}` : ''}
                          {repeatText ? ` · ${repeatText}` : ''}
                          {showAllUsers && ev.owner_chat_id && ev.owner_chat_id !== user?.chat_id
                            ? ` · ${userNameByChat[ev.owner_chat_id] ?? 'Семья'}`
                            : ''}
                        </span>
                      </div>
                      <button
                        type="button"
                        className="icon-btn"
                        aria-label={repeating ? 'Удалить всю серию' : 'Удалить событие'}
                        disabled={remove.isPending || update.isPending}
                        onClick={() => remove.mutate(ev.id)}
                      >
                        ×
                      </button>
                      <div className="events-side__notify">
                        <RepeatFields
                          id={`event-repeat-${ev.id}-${ev.starts_at}`}
                          value={repeatFrom(ev)}
                          startsAt={ev.series_starts_at || ev.starts_at}
                          disabled={update.isPending || remove.isPending}
                          onChange={(next) => {
                            if (next.repeat === 'weekdays' && !(next.repeat_weekdays ?? []).length) return
                            update.mutate({ id: ev.id, ...repeatPayload(next) })
                          }}
                        />
                        <NotifyFields
                          id={`event-notify-${ev.id}-${ev.starts_at}`}
                          value={ev}
                          onChange={(next) => update.mutate({ id: ev.id, ...next })}
                          disabled={update.isPending || remove.isPending}
                          showEveryone
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </aside>
        </div>
      )}
    </div>
  )
}
