import { moneyCompact } from '../../lib/format'
import { periodLabel, periodShort } from './api'

export default function UtilitiesChart({ bills, selectedId, onSelect }) {
  if (!bills.length) return null
  const max = Math.max(...bills.map((bill) => Number(bill.total) || 0), 1)

  return (
    <div className="spend-chart util-chart">
      <p className="spend-chart__hint">Итого по месяцам. Нажмите столбик, чтобы открыть счёт.</p>
      <div className="spend-chart__plot" role="group" aria-label="Сумма коммунальных платежей по месяцам">
        {bills.map((bill) => {
          const total = Number(bill.total) || 0
          const height = Math.max(4, (total / max) * 140)
          const selected = bill.id === selectedId
          return (
            <button
              key={bill.id}
              type="button"
              className={`spend-chart__col spend-chart__col--btn${selected ? ' spend-chart__col--on' : ''}`}
              onClick={() => onSelect(bill.id)}
              aria-pressed={selected}
              aria-label={`${periodLabel(bill)}, ${moneyCompact(total)}${bill.paid ? ', оплачено' : ''}`}
            >
              <div className="spend-chart__meta" title={moneyCompact(total)}>
                {moneyCompact(total)}
              </div>
              <div className="spend-chart__bar-wrap">
                <div
                  className={`spend-chart__bar util-chart__bar${bill.paid ? ' util-chart__bar--paid' : ''}`}
                  style={{ height: `${height}px` }}
                />
              </div>
              <time className="spend-chart__day">{periodShort(bill)}</time>
            </button>
          )
        })}
      </div>
    </div>
  )
}
