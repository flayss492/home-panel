import { ArrowLeft } from 'lucide-react'
import { money, shortDate } from '../../lib/format'
import { userColor } from '../../lib/userColors'
import { CATEGORIES, dailySpendByUser, sumByUser } from './api'
import DailySpendChart from './DailySpendChart'

export default function CategoryDetail({
  category,
  items,
  periodTotal,
  users,
  userNameByChat,
  showAllUsers,
  onBack,
}) {
  const catTotal = items.reduce((s, e) => s + Number(e.amount), 0)
  const share = periodTotal > 0 ? Math.round((catTotal / periodTotal) * 100) : 0
  const series = dailySpendByUser(items)
  const byUser = sumByUser(items)

  return (
    <div className="cat-detail">
      <button type="button" className="cat-detail__back btn btn--ghost btn--sm" onClick={onBack}>
        <ArrowLeft size={16} aria-hidden /> К категориям
      </button>

      <header className="cat-detail__head">
        <h3 className="cat-detail__title">{CATEGORIES[category] ?? category}</h3>
        <p className="cat-detail__summary">
          <span className="cat-detail__sum">{money(catTotal)}</span>
          <span className="cat-detail__sep">·</span>
          {items.length} {items.length === 1 ? 'платёж' : items.length < 5 ? 'платежа' : 'платежей'}
          {periodTotal > 0 && (
            <>
              <span className="cat-detail__sep">·</span>
              {share}% за период
            </>
          )}
        </p>
      </header>

      {showAllUsers && Object.keys(byUser).length > 0 && (
        <ul className="cat-detail__people">
          {Object.entries(byUser)
            .sort((a, b) => b[1] - a[1])
            .map(([chatId, sum]) => (
              <li key={chatId}>
                <span
                  className="cat-detail__dot"
                  style={{ background: userColor(chatId, users) }}
                  aria-hidden
                />
                <span className="cat-detail__person">{userNameByChat[chatId] ?? 'Семья'}</span>
                <span className="cat-detail__person-sum">{money(sum)}</span>
              </li>
            ))}
        </ul>
      )}

      {series.length > 0 ? (
        <DailySpendChart
          series={series}
          users={users}
          userNameByChat={userNameByChat}
        />
      ) : null}

      <ul className="cat-detail__payments">
        {items.map((e) => (
          <li key={e.id} className="cat-detail__payment">
            <div className="cat-detail__payment-text">
              <strong>{e.title}</strong>
              <span className="cat-detail__payment-meta">
                {shortDate(e.spent_at)}
                {showAllUsers && e.owner_chat_id
                  ? ` · ${userNameByChat[e.owner_chat_id] ?? 'Семья'}`
                  : ''}
              </span>
            </div>
            <span className="cat-detail__payment-sum">{money(e.amount)}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}