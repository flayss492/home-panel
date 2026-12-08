import { useState } from 'react'
import { Plus } from 'lucide-react'
import { events } from './api'
import { Empty, PageHead, Row } from '../../components/ui/Parts'
import { dayLabel, timeLabel } from '../../lib/format'

export default function EventsPage() {
  const { data = [], isLoading } = events.useList({ upcoming: true })
  const create = events.useCreate()
  const remove = events.useRemove()
  const [f, setF] = useState({ title: '', starts_at: '', location: '' })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = (e) => {
    e.preventDefault()
    if (!f.title.trim() || !f.starts_at) return
    create.mutate({ title: f.title.trim(), starts_at: f.starts_at, location: f.location.trim() || null })
    setF({ title: '', starts_at: '', location: '' })
  }

  // группируем по дням
  const groups = data.reduce((acc, ev) => {
    const key = ev.starts_at.slice(0, 10)
    ;(acc[key] ||= []).push(ev)
    return acc
  }, {})

  return (
    <>
      <PageHead title="События" hint="Ближайшие планы семьи" />

      <form className="form" onSubmit={submit}>
        <input value={f.title} onChange={set('title')} placeholder="Название события" aria-label="Название" />
        <input type="datetime-local" value={f.starts_at} onChange={set('starts_at')} aria-label="Дата и время" />
        <input value={f.location} onChange={set('location')} placeholder="Где" aria-label="Место" />
        <button className="btn"><Plus size={16} /> Добавить</button>
      </form>

      {isLoading ? null : data.length === 0 ? (
        <Empty>Предстоящих событий нет. Добавьте первое выше.</Empty>
      ) : (
        Object.entries(groups).map(([day, items]) => (
          <section key={day} className="group">
            <h3>{dayLabel(day)}</h3>
            <ul className="list">
              {items.map((ev) => (
                <Row key={ev.id} title={ev.title} meta={ev.location} aside={timeLabel(ev.starts_at)}
                  onDelete={() => remove.mutate(ev.id)} />
              ))}
            </ul>
          </section>
        ))
      )}
    </>
  )
}
