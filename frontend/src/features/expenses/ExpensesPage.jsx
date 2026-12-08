import { useState } from 'react'
import { Plus } from 'lucide-react'
import { CATEGORIES, expenses, summarize } from './api'
import CategoryBars from './CategoryBars'
import { Empty, PageHead, Row } from '../../components/ui/Parts'
import { money, shortDate, todayISO } from '../../lib/format'

export default function ExpensesPage() {
  const { data = [], isLoading } = expenses.useList({ days: 30 })
  const create = expenses.useCreate()
  const remove = expenses.useRemove()
  const [f, setF] = useState({ title: '', amount: '', category: 'food', spent_at: todayISO() })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const { total, cats } = summarize(data)

  const submit = (e) => {
    e.preventDefault()
    const amount = parseFloat(String(f.amount).replace(',', '.'))
    if (!f.title.trim() || !(amount > 0)) return
    create.mutate({ ...f, title: f.title.trim(), amount })
    setF({ ...f, title: '', amount: '' })
  }

  return (
    <>
      <PageHead title="Траты" hint="За последние 30 дней">
        <div className="total">{money(total)}</div>
      </PageHead>

      <form className="form" onSubmit={submit}>
        <input value={f.title} onChange={set('title')} placeholder="На что потратили?" aria-label="Название" />
        <input className="w-sm" inputMode="decimal" value={f.amount} onChange={set('amount')} placeholder="Сумма" aria-label="Сумма" />
        <select value={f.category} onChange={set('category')} aria-label="Категория">
          {Object.entries(CATEGORIES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <input className="w-date" type="date" value={f.spent_at} onChange={set('spent_at')} aria-label="Дата" />
        <button className="btn"><Plus size={16} /> Добавить</button>
      </form>

      {isLoading ? null : data.length === 0 ? (
        <Empty>За месяц трат нет. Запишите первую выше.</Empty>
      ) : (
        <div className="split">
          <ul className="list">
            {data.map((e) => (
              <Row key={e.id} title={e.title}
                meta={`${CATEGORIES[e.category] ?? e.category} · ${shortDate(e.spent_at)}`}
                aside={money(e.amount)} onDelete={() => remove.mutate(e.id)} />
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
