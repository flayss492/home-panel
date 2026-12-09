import { useMemo, useState } from 'react'
import { Plus } from 'lucide-react'
import FamilyScopeToggle from '../../components/ui/FamilyScopeToggle'
import PageToolbar from '../../components/ui/PageToolbar'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { CATEGORIES, expenses, expensesInCategory, summarize } from './api'
import CategoryBars from './CategoryBars'
import CategoryDetail from './CategoryDetail'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { money, shortDate, todayISO } from '../../lib/format'

const MAX_AMOUNT = 999_999_999_999.99

export default function ExpensesPage() {
  const { user, users } = useCurrentUser()
  const [period, setPeriod] = useState('month')
  const [showAllUsers, setShowAllUsers] = useState(false)
  const [selectedCategory, setSelectedCategory] = useState(null)

  const listParams = useMemo(
    () =>
      period === 'today'
        ? { day: todayISO(), all_users: showAllUsers }
        : { days: 30, all_users: showAllUsers },
    [period, showAllUsers],
  )

  const { data = [], isLoading, isError, error, refetch } = expenses.useList(listParams)
  const create = expenses.useCreate()
  const remove = expenses.useRemove()
  const [f, setF] = useState({ title: '', amount: '', category: 'groceries', spent_at: todayISO() })
  const [formError, setFormError] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const { total, cats } = summarize(data)

  const userNameByChat = useMemo(
    () => Object.fromEntries(users.map((u) => [u.chat_id, u.name])),
    [users],
  )

  const categoryItems = selectedCategory ? expensesInCategory(data, selectedCategory) : []

  const submit = (e) => {
    e.preventDefault()
    const trimmed = f.title.trim()
    const amount = parseFloat(String(f.amount).replace(',', '.'))
    if (!trimmed) return
    if (!(amount > 0) || amount > MAX_AMOUNT) {
      setFormError(new Error('Введите сумму больше нуля (до 12 цифр).'))
      return
    }
    setFormError(null)
    create.mutate(
      { ...f, title: trimmed, amount },
      {
        onSuccess: () => setF({ ...f, title: '', amount: '' }),
        onError: (err) => setFormError(err),
      },
    )
  }

  const authorLabel = (chatId) => {
    if (!showAllUsers || !chatId || chatId === user?.chat_id) return null
    return userNameByChat[chatId] ?? 'Семья'
  }

  return (
    <>
      <PageHead
        title="Траты"
        hint={period === 'today' ? 'Только сегодня' : 'За последние 30 дней'}
      >
        <PageToolbar className="page-toolbar--expenses">
          <div className="tabs" role="tablist" aria-label="Период">
            <button
              type="button"
              role="tab"
              className={`tab${period === 'month' ? ' tab--on' : ''}`}
              aria-selected={period === 'month'}
              onClick={() => {
                setPeriod('month')
                setSelectedCategory(null)
              }}
            >
              30 дней
            </button>
            <button
              type="button"
              role="tab"
              className={`tab${period === 'today' ? ' tab--on' : ''}`}
              aria-selected={period === 'today'}
              onClick={() => {
                setPeriod('today')
                setSelectedCategory(null)
              }}
            >
              Сегодня
            </button>
          </div>
          <FamilyScopeToggle
            id="expenses-all-users"
            showAllUsers={showAllUsers}
            onChange={(v) => {
              setShowAllUsers(v)
              setSelectedCategory(null)
            }}
          />
          <div className="page-toolbar__accent total">{money(total)}</div>
        </PageToolbar>
      </PageHead>

      <form className="form" onSubmit={submit} noValidate>
        <input
          value={f.title}
          onChange={set('title')}
          placeholder="На что потратили?"
          aria-label="Название"
          maxLength={LIMITS.title}
          required
        />
        <input
          className="w-sm"
          inputMode="decimal"
          value={f.amount}
          onChange={set('amount')}
          placeholder="Сумма, ₽"
          aria-label="Сумма в рублях"
          required
        />
        <select value={f.category} onChange={set('category')} aria-label="Категория">
          {Object.entries(CATEGORIES).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        <div className="form-date">
          <input className="w-date" type="date" value={f.spent_at} onChange={set('spent_at')} aria-label="Дата" />
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={() => setF({ ...f, spent_at: todayISO() })}
          >
            Сегодня
          </button>
        </div>
        <button className="btn" type="submit" disabled={create.isPending || !f.title.trim() || !f.amount}>
          <Plus size={16} /> {create.isPending ? 'Добавляем…' : 'Добавить'}
        </button>
      </form>
      <FormFeedback error={formError} />

      {isLoading ? (
        <Loading>Загружаем траты…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>{period === 'today' ? 'Сегодня трат пока нет.' : 'За месяц трат нет. Запишите первую выше.'}</Empty>
      ) : (
        <div className="split">
          <ul className="list">
            {data.map((e) => {
              const who = authorLabel(e.owner_chat_id)
              return (
                <Row
                  key={e.id}
                  title={e.title}
                  meta={`${CATEGORIES[e.category] ?? e.category} · ${shortDate(e.spent_at)}${who ? ` · ${who}` : ''}`}
                  aside={money(e.amount)}
                  busy={remove.isPending}
                  onDelete={() => remove.mutate(e.id)}
                />
              )
            })}
          </ul>
          <div className="panel panel--exp-cats">
            {selectedCategory ? (
              <CategoryDetail
                category={selectedCategory}
                items={categoryItems}
                periodTotal={total}
                users={users}
                userNameByChat={userNameByChat}
                showAllUsers={showAllUsers}
                onBack={() => setSelectedCategory(null)}
              />
            ) : (
              <>
                <h3>По категориям</h3>
                <p className="panel__hint">Нажмите на категорию — график по дням и список платежей</p>
                <CategoryBars
                  cats={cats}
                  total={total}
                  selectedKey={selectedCategory}
                  onSelect={setSelectedCategory}
                />
              </>
            )}
          </div>
        </div>
      )}
    </>
  )
}