import { useState } from 'react'
import { Plus } from 'lucide-react'
import { events } from './api'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { dayLabel, timeLabel } from '../../lib/format'

export default function EventsPage() {
  const { data = [], isLoading, isError, error, refetch } = events.useList({ upcoming: true })
  const create = events.useCreate()
  const remove = events.useRemove()
  const [f, setF] = useState({ title: '', starts_at: '', location: '' })
  const [formError, setFormError] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = (e) => {
    e.preventDefault()
    const trimmed = f.title.trim()
    if (!trimmed) return
    if (!f.starts_at) {
      setFormError(new Error('Укажите дату и время события.'))
      return
    }
    setFormError(null)
    create.mutate(
      { title: trimmed, starts_at: f.starts_at, location: f.location.trim() || null },
      {
        onSuccess: () => setF({ title: '', starts_at: '', location: '' }),
        onError: (err) => setFormError(err),
      },
    )
  }

  const groups = data.reduce((acc, ev) => {
    const key = ev.starts_at?.slice(0, 10) ?? 'unknown'
    ;(acc[key] ||= []).push(ev)
    return acc
  }, {})

  return (
    <>
      <PageHead title="События" hint="Ближайшие планы семьи" />

      <form className="form" onSubmit={submit} noValidate>
        <input
          value={f.title}
          onChange={set('title')}
          placeholder="Название события"
          aria-label="Название"
          maxLength={LIMITS.title}
          required
        />
        <input
          type="datetime-local"
          value={f.starts_at}
          onChange={set('starts_at')}
          aria-label="Дата и время"
          required
        />
        <input
          value={f.location}
          onChange={set('location')}
          placeholder="Где"
          aria-label="Место"
          maxLength={LIMITS.location}
        />
        <button className="btn" type="submit" disabled={create.isPending || !f.title.trim() || !f.starts_at}>
          <Plus size={16} /> {create.isPending ? 'Добавляем…' : 'Добавить'}
        </button>
      </form>
      <FormFeedback error={formError} />

      {isLoading ? (
        <Loading>Загружаем события…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>Предстоящих событий нет. Добавьте первое выше.</Empty>
      ) : (
        Object.entries(groups).map(([day, items]) => (
          <section key={day} className="group">
            <h3>{dayLabel(day)}</h3>
            <ul className="list">
              {items.map((ev) => (
                <Row
                  key={ev.id}
                  title={ev.title}
                  meta={ev.location}
                  aside={timeLabel(ev.starts_at)}
                  busy={remove.isPending}
                  onDelete={() => remove.mutate(ev.id)}
                />
              ))}
            </ul>
          </section>
        ))
      )}
    </>
  )
}