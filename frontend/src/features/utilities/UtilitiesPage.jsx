import { useMemo, useState } from 'react'
import { Empty, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { money } from '../../lib/format'
import { periodLabel, useUtilityBills } from './api'
import UtilitiesChart from './UtilitiesChart'

function qty(value) {
  if (value == null || value === '') return '—'
  const number = Number(value)
  if (!Number.isFinite(number)) return '—'
  return number.toLocaleString('ru-RU', { maximumFractionDigits: 3 })
}

export default function UtilitiesPage() {
  const query = useUtilityBills()
  const bills = useMemo(() => query.data ?? [], [query.data])
  const [picked, setPicked] = useState(null)
  const selected = bills.find((bill) => bill.id === picked) ?? bills[bills.length - 1] ?? null

  return (
    <>
      <PageHead
        title="Коммунальные платежи"
        hint="Счета из таблицы. Новый месяц проверяется с 10-го числа в 09:00 МСК."
      >
        {bills.length > 0 && selected ? (
          <label className="util-month">
            <span className="util-month__label">Месяц</span>
            <select
              value={selected.id}
              onChange={(event) => setPicked(Number(event.target.value))}
              aria-label="Месяц"
            >
              {bills.map((bill) => (
                <option key={bill.id} value={bill.id}>
                  {periodLabel(bill)}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </PageHead>

      {query.isLoading ? (
        <Loading />
      ) : query.isError ? (
        <LoadError error={query.error} onRetry={() => query.refetch()} />
      ) : bills.length === 0 ? (
        <Empty>
          Счетов пока нет. Месяц попадает сюда, когда в таблице заполнен итог, электричество и
          хотя бы одно начисление за воду.
        </Empty>
      ) : (
        <>
          <UtilitiesChart bills={bills} selectedId={selected?.id} onSelect={setPicked} />
          {selected ? <BillDetails bill={selected} /> : null}
        </>
      )}
    </>
  )
}

function BillDetails({ bill }) {
  const tariffs = Object.entries(bill.tariffs ?? {})
  return (
    <section className="util-bill" aria-label={periodLabel(bill)}>
      <header className="util-bill__head">
        <div>
          <h2>{periodLabel(bill)}</h2>
          <p className={`util-status${bill.paid ? ' util-status--paid' : ''}`}>
            {bill.paid ? 'Оплачено' : 'Не оплачено'}
          </p>
        </div>
        <p className="total total--big">{money(bill.total)}</p>
      </header>

      <h3>Стоимость за единицу</h3>
      <ul className="util-lines">
        {tariffs.map(([name, price]) => (
          <li key={name}>
            <span className="util-lines__name">{name}</span>
            <span className="util-lines__sum">{money(price)}</span>
          </li>
        ))}
      </ul>

      <h3>Показания</h3>
      <ul className="util-lines">
        {(bill.readings ?? []).map((row) => (
          <li key={row.name}>
            <div className="util-lines__text">
              <span className="util-lines__name">{row.name}</span>
              <span className="util-lines__meta">
                {qty(row.current)} → {qty(row.previous)} · расход {qty(row.usage)}
              </span>
            </div>
            <span className="util-lines__sum">{money(row.cost)}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
