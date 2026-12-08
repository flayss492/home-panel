import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading } from '../../components/ui/Parts'
import { money } from '../../lib/format'
import { expenses, summarize } from './api'
import CategoryBars from './CategoryBars'

export default function ExpensesWidget() {
  const { data = [], isLoading, isError, error, refetch } = expenses.useList({ days: 30 })
  const { total, cats } = summarize(data)

  return (
    <Card title="Расходы за месяц" to="/expenses" accent="var(--c-money)" layout="wide">
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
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
