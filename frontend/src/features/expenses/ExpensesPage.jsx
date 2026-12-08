import { useState } from 'react'
import { Plus } from 'lucide-react'
import { CATEGORIES, expenses, summarize } from './api'
import CategoryBars from './CategoryBars'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { money, shortDate, todayISO } from '../../lib/format'

const MAX_AMOUNT = 999_999_999_999.99

export default function ExpensesPage() {
  const [period, setPeriod] = useState('month')
  const listParams = period === 'today' ? { day: todayISO() } : { days: 30 }
  const { data = [], isLoading, isError, error, refetch } = expenses.useList(listParams)
  const create = expenses.useCreate()
  const remove = expenses.useRemove()
  const [f, setF] = useState({ title: '', amount: '', category: 'groceries', spent_at: todayISO() })
  const [formError, setFormError] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const { total, cats } = summarize(data)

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
      <PageHead title="Траты" hint={period === 'today' ? 'Только сегодня' : 'За последние 30 дней'}>
        <div className="exp-head">
          <div className="tabs" role="tablist" aria-label="Период">
            <button
              type="button"
              role="tab"
              className={`tab${period === 'month' ? ' tab--on' : ''}`}
              aria-selected={period === 'month'}
              onClick={() => setPeriod('month')}
            >
              30 дней
            </button>
            <button
              type="button"
              role="tab"
              className={`tab${period === 'today' ? ' tab--on' : ''}`}
              aria-selected={period === 'today'}
              onClick={() => setPeriod('today')}
            >
              Сегодня
            </button>
          </div>
          <div className="total">{money(total)}</div>
        </div>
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
            {data.map((e) => (
              <Row
                key={e.id}
                title={e.title}
                meta={`${CATEGORIES[e.category] ?? e.category} · ${shortDate(e.spent_at)}`}
                aside={money(e.amount)}
                busy={remove.isPending}
                onDelete={() => remove.mutate(e.id)}
              />
            ))}
          </ul>
          <div className="panel">
            <h3>По категориям</h3>
            <CategoryBars cats={cats} total={total} />
          </div>
        </div>
      )}
    </>
  )
}