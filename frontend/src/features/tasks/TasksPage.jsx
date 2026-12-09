import { useMemo, useState } from 'react'
import { Plus } from 'lucide-react'
import FamilyScopeToggle from '../../components/ui/FamilyScopeToggle'
import PageToolbar from '../../components/ui/PageToolbar'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { tasks } from './api'
import NotifyFields, { clockValue, emptyNotify } from '../../components/ui/NotifyFields'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { shortDate, todayISO } from '../../lib/format'

const SCOPES = [
  { id: 'today', label: 'Сегодня' },
  { id: 'all', label: 'Все дела' },
]
const PANEL_ID = 'tasks-panel'

export default function TasksPage() {
  const { user, users } = useCurrentUser()
  const [scope, setScope] = useState('today')
  const [showAllUsers, setShowAllUsers] = useState(false)

  const listParams = useMemo(
    () => ({ scope, all_users: showAllUsers }),
    [scope, showAllUsers],
  )

  const { data = [], isLoading, isError, error, refetch } = tasks.useList(listParams)
  const create = tasks.useCreate()
  const update = tasks.useUpdate()
  const remove = tasks.useRemove()
  const [title, setTitle] = useState('')
  const [due, setDue] = useState(todayISO())
  const [dueTime, setDueTime] = useState('09:00')
  const [notify, setNotify] = useState(emptyNotify)
  const [formError, setFormError] = useState(null)
  const listBusy = update.isPending || remove.isPending

  const userNameByChat = useMemo(
    () => Object.fromEntries(users.map((u) => [u.chat_id, u.name])),
    [users],
  )

  const submit = (e) => {
    e.preventDefault()
    const trimmed = title.trim()
    if (!trimmed) return
    if (notify.notify_enabled && !due) {
      setFormError(new Error('Укажите срок, чтобы прислать напоминание.'))
      return
    }
    setFormError(null)
    create.mutate(
      {
        title: trimmed,
        due_date: due || null,
        due_time: notify.notify_enabled ? dueTime || '09:00' : null,
        ...notify,
      },
      {
        onSuccess: () => {
          setTitle('')
          setNotify(emptyNotify())
          setDueTime('09:00')
        },
        onError: (err) => setFormError(err),
      },
    )
  }
  const overdue = (t) => !t.done && t.due_date && t.due_date < todayISO()

  const taskMeta = (t) => {
    const parts = []
    if (overdue(t)) parts.push('Просрочено')
    if (showAllUsers && t.owner_chat_id && t.owner_chat_id !== user?.chat_id) {
      parts.push(userNameByChat[t.owner_chat_id] ?? 'Семья')
    }
    return parts.length ? parts.join(' · ') : null
  }

  return (
    <>
      <PageHead title="Список дел" hint="На сегодня. В полночь список очищается">
        <PageToolbar>
          <div className="tabs" role="tablist" aria-label="Фильтр дел">
            {SCOPES.map((s) => (
              <button
                key={s.id}
                type="button"
                role="tab"
                id={`tab-tasks-${s.id}`}
                aria-selected={scope === s.id}
                aria-controls={PANEL_ID}
                className={`tab ${scope === s.id ? 'tab--on' : ''}`}
                onClick={() => setScope(s.id)}
              >
                {s.label}
              </button>
            ))}
          </div>
          <FamilyScopeToggle
            id="tasks-all-users"
            showAllUsers={showAllUsers}
            onChange={setShowAllUsers}
          />
        </PageToolbar>
      </PageHead>

      <form className="form" onSubmit={submit} noValidate>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Новое дело"
          aria-label="Название"
          maxLength={LIMITS.title}
          required
        />
        <input
          className="w-date"
          type="date"
          value={due}
          onChange={(e) => setDue(e.target.value)}
          aria-label="Срок"
        />
        <NotifyFields
          id="task-create-notify"
          value={notify}
          onChange={setNotify}
          showTime
          time={dueTime}
          onTimeChange={setDueTime}
          disabled={create.isPending}
          showEveryone
        />
        <button className="btn" type="submit" disabled={create.isPending || !title.trim()}>
          <Plus size={16} /> {create.isPending ? 'Добавляем…' : 'Добавить'}
        </button>
      </form>
      <FormFeedback error={formError} />

      {isLoading ? (
        <Loading>Загружаем дела…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>{scope === 'today' ? 'На сегодня дел нет.' : 'Дел пока нет.'}</Empty>
      ) : (
        <ul id={PANEL_ID} className="list" role="tabpanel" aria-labelledby={`tab-tasks-${scope}`}>
          {data.map((t) => {
            const meta = taskMeta(t)
            return (
              <Row
                key={t.id}
                checked={t.done}
                title={t.title}
                meta={meta}
                {...(overdue(t) ? { metaClassName: 'row__meta--warn' } : {})}
                aside={t.due_date ? shortDate(t.due_date) : 'без срока'}
                busy={listBusy}
                onToggle={() => update.mutate({ id: t.id, done: !t.done })}
                onDelete={() => remove.mutate(t.id)}
                footer={
                  <NotifyFields
                    id={`task-notify-${t.id}`}
                    value={t}
                    onChange={(next) =>
                      update.mutate({
                        id: t.id,
                        ...next,
                        ...(next.notify_enabled && !t.notify_enabled
                          ? { due_time: clockValue(t.due_time) }
                          : {}),
                      })
                    }
                    showTime
                    time={clockValue(t.due_time)}
                    onTimeChange={(due_time) => update.mutate({ id: t.id, due_time })}
                    disabled={listBusy || !t.due_date}
                    hint={t.due_date ? null : 'Укажите срок, чтобы включить напоминание'}
                    showEveryone
                  />
                }
              />
            )
          })}
        </ul>
      )}
    </>
  )
}