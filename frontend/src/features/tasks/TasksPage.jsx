import { useState } from 'react'
import { Plus } from 'lucide-react'
import { tasks } from './api'
import { Empty, PageHead, Row } from '../../components/ui/Parts'
import { shortDate, todayISO } from '../../lib/format'

const SCOPES = [
  { id: 'today', label: 'Сегодня' },
  { id: 'all', label: 'Все дела' },
]

export default function TasksPage() {
  const [scope, setScope] = useState('today')
  const { data = [], isLoading } = tasks.useList({ scope })
  const create = tasks.useCreate()
  const update = tasks.useUpdate()
  const remove = tasks.useRemove()
  const [title, setTitle] = useState('')
  const [due, setDue] = useState(todayISO())

  const submit = (e) => {
    e.preventDefault()
    if (!title.trim()) return
    create.mutate({ title: title.trim(), due_date: due || null })
    setTitle('')
  }
  const overdue = (t) => !t.done && t.due_date && t.due_date < todayISO()

  return (
    <>
      <PageHead title="Список дел" hint="Что нужно сделать">
        <div className="tabs" role="tablist">
          {SCOPES.map((s) => (
            <button key={s.id} role="tab" aria-selected={scope === s.id}
              className={`tab ${scope === s.id ? 'tab--on' : ''}`} onClick={() => setScope(s.id)}>
              {s.label}
            </button>
          ))}
        </div>
      </PageHead>

      <form className="form" onSubmit={submit}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Новое дело" aria-label="Название" />
        <input className="w-date" type="date" value={due} onChange={(e) => setDue(e.target.value)} aria-label="Срок" />
        <button className="btn"><Plus size={16} /> Добавить</button>
      </form>

      {isLoading ? null : data.length === 0 ? (
        <Empty>{scope === 'today' ? 'На сегодня дел нет.' : 'Дел пока нет.'}</Empty>
      ) : (
        <ul className="list">
          {data.map((t) => (
            <Row key={t.id} checked={t.done} title={t.title}
              meta={overdue(t) ? 'Просрочено' : null}
              aside={t.due_date ? shortDate(t.due_date) : 'без срока'}
              onToggle={() => update.mutate({ id: t.id, done: !t.done })}
              onDelete={() => remove.mutate(t.id)} />
          ))}
        </ul>
      )}
    </>
  )
}
