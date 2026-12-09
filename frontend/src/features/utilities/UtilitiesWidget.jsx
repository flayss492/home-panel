import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading } from '../../components/ui/Parts'
import { money } from '../../lib/format'
import { periodLabel, useUtilityBills } from './api'

export default function UtilitiesWidget() {
  const { data = [], isLoading, isError, error, refetch } = useUtilityBills()
  const latest = data[data.length - 1]

  return (
    <Card title="Коммунальные" to="/utilities" accent="var(--c-util)">
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : !latest ? (
        <Empty>Счетов пока нет.</Empty>
      ) : (
        <>
          <div className="total total--big">{money(latest.total)}</div>
          <p className="util-widget__meta">
            {periodLabel(latest)}
            <span className={`util-status${latest.paid ? ' util-status--paid' : ''}`}>
              {latest.paid ? 'оплачено' : 'не оплачено'}
            </span>
          </p>
        </>
      )}
    </Card>
  )
}
