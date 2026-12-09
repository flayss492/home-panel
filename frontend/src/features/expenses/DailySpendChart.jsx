import { money, shortDate } from '../../lib/format'
import { userColor } from '../../lib/userColors'

export default function DailySpendChart({
  series,
  users,
  userNameByChat,
  selectedDay,
  onSelectDay,
  maxBarHeight = 140,
}) {
  if (!series.length) return null

  const maxDayTotal = Math.max(...series.map((d) => d.total), 1)
  const legendIds = [
    ...new Set(series.flatMap((d) => Object.keys(d.byUser))),
  ].filter((id) => id !== 'unknown')

  return (
    <div className="spend-chart">
      <p className="spend-chart__hint">Нажмите на столбик — список платежей за день</p>
      {legendIds.length > 0 && (
        <ul className="spend-chart__legend" aria-label="Участники">
          {legendIds.map((chatId) => (
            <li key={chatId}>
              <span
                className="spend-chart__swatch"
                style={{ background: userColor(chatId, users) }}
                aria-hidden
              />
              {userNameByChat[chatId] ?? 'Семья'}
            </li>
          ))}
        </ul>
      )}
      <div
        className="spend-chart__plot"
        role="group"
        aria-label="Сумма трат по дням"
        style={{ '--spend-chart-h': `${maxBarHeight}px` }}
      >
        {series.map((day) => {
          const barH = (day.total / maxDayTotal) * maxBarHeight
          const segments = Object.entries(day.byUser).sort((a, b) => b[1] - a[1])
          const selected = selectedDay === day.day
          return (
            <button
              key={day.day}
              type="button"
              className={`spend-chart__col spend-chart__col--btn${selected ? ' spend-chart__col--on' : ''}`}
              onClick={() => onSelectDay(selected ? null : day.day)}
              aria-pressed={selected}
              aria-label={`${shortDate(day.day)}, ${money(day.total)}`}
            >
              <div className="spend-chart__meta" title={money(day.total)}>
                {money(day.total)}
              </div>
              <div className="spend-chart__bar-wrap">
                <div className="spend-chart__bar" style={{ height: `${barH}px` }}>
                  {segments.map(([chatId, sum]) => (
                    <div
                      key={chatId}
                      className="spend-chart__seg"
                      style={{
                        flexGrow: sum,
                        background: userColor(chatId, users),
                      }}
                      title={`${userNameByChat[chatId] ?? 'Семья'}: ${money(sum)}`}
                    />
                  ))}
                </div>
              </div>
              <time className="spend-chart__day" dateTime={day.day}>
                {shortDate(day.day)}
              </time>
            </button>
          )
        })}
      </div>
    </div>
  )
}