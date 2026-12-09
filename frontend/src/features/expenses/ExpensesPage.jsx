import { useMemo, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Plus, Sparkles } from 'lucide-react'
import { api } from '../../api/client'
import FamilyScopeToggle from '../../components/ui/FamilyScopeToggle'
import PageToolbar from '../../components/ui/PageToolbar'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { CATEGORIES, expenses, expensesInCategory, summarize } from './api'
import CategoryBars from './CategoryBars'
import CategoryDetail from './CategoryDetail'
import { Empty, FormFeedback, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { money, todayISO } from '../../lib/format'

const MAX_AMOUNT = 999_999_999_999.99

export default function ExpensesPage() {
  const { users } = useCurrentUser()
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
  const [analyzeNote, setAnalyzeNote] = useState(null)
  const analyze = useMutation({
    mutationFn: () => api.post('/api/expenses/analyze', undefined, { timeout: 150_000 }),
    onSuccess: () => setAnalyzeNote('Разбор отправлен в личные сообщения бота.'),
  })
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

      <div className="exp-analyze">
        <button
          type="button"
          className="btn btn--ghost"
          aria-describedby="expenses-analyze-hint"
          disabled={analyze.isPending}
          onClick={() => {
            setAnalyzeNote(null)
            analyze.mutate()
          }}
        >
          <Sparkles size={16} />
          {analyze.isPending ? 'Готовим разбор…' : 'AI-разбор моих трат'}
        </button>
        <p className="panel__hint" id="expenses-analyze-hint">
          Последние 30 дней против предыдущих 30. Сообщение придёт в личные сообщения бота.
        </p>
        {analyzeNote && !analyze.isError ? <p className="panel__hint exp-analyze__note">{analyzeNote}</p> : null}
        <FormFeedback error={analyze.error} />
      </div>

      {isLoading ? (
        <Loading>Загружаем траты…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>{period === 'today' ? 'Сегодня трат пока нет.' : 'За месяц трат нет. Запишите первую выше.'}</Empty>
      ) : (
        <div className="panel panel--exp-cats panel--exp-wide">
          {selectedCategory ? (
            <CategoryDetail
              category={selectedCategory}
              items={categoryItems}
              periodTotal={total}
              users={users}
              userNameByChat={userNameByChat}
              showAllUsers={showAllUsers}
              onBack={() => setSelectedCategory(null)}
              onDelete={(id) => remove.mutate(id)}
              deleteBusy={remove.isPending}
            />
          ) : (
            <>
              <h3>По категориям</h3>
              <p className="panel__hint">Выберите категорию — график по дням и платежи за выбранный день</p>
              <CategoryBars
                cats={cats}
                total={total}
                selectedKey={selectedCategory}
                onSelect={setSelectedCategory}
              />
            </>
          )}
        </div>
      )}
    </>
  )
}