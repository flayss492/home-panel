import { Wallet } from 'lucide-react'
import Card from '../../components/ui/Card'
import { Empty } from '../../components/ui/Parts'
import { money } from '../../lib/format'
import { expenses, summarize } from './api'
import CategoryBars from './CategoryBars'

export default function ExpensesWidget() {
  const { data = [] } = expenses.useList({ days: 30 })
  const { total, cats } = summarize(data)

  return (
    <Card title="Расходы за месяц" icon={Wallet} to="/expenses" accent="var(--c-money)">
      {data.length === 0 ? (
        <Empty>Трат за последние 30 дней нет.</Empty>
      ) : (
        <>
          <div className="total total--big">{money(total)}</div>
          <CategoryBars cats={cats} total={total} limit={4} />
        </>
      )}
    </Card>
  )
}
