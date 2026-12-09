import { Link } from 'react-router-dom'
import { dayLabel, moneyCompact, timeLabel } from '../../lib/format'
import { tasks } from '../../features/tasks/api'
import { shopping } from '../../features/shopping/api'
import { events } from '../../features/events/api'
import { expenses, summarize } from '../../features/expenses/api'
import { ACTIVITY_CATEGORIES, PET_DISPLAY_NAME, petHome } from '../../features/pets/api'
import { pickNextPetCare } from '../../features/pets/petSchedule'

function tasksTodayLabel(n) {
  const mod10 = n % 10
  const mod100 = n % 100
  if (mod10 === 1 && mod100 !== 11) return 'дело на сегодня'
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return 'дела на сегодня'
  return 'дел на сегодня'
}

export default function PriorityNow() {
  const tasksQ = tasks.useList({ scope: 'today' })
  const shoppingQ = shopping.useOpenItems()
  const eventsQ = events.useList({ upcoming: true })
  const expensesQ = expenses.useList({ days: 30 })
  const petQ = petHome.useHome()

  const loading =
    tasksQ.isLoading || shoppingQ.isLoading || eventsQ.isLoading || expensesQ.isLoading || petQ.isLoading
  const error = tasksQ.isError || shoppingQ.isError || eventsQ.isError || expensesQ.isError

  const todayTasks = tasksQ.data ?? []
  const openTasks = todayTasks.filter((t) => !t.done)
  const openShopping = shoppingQ.data ?? []
  const nextEvent = (eventsQ.data ?? [])[0]
  const expenseSummary = summarize(expensesQ.data ?? [])
  const petNext = pickNextPetCare(petQ.data)

  const retry = () => {
    tasksQ.refetch()
    shoppingQ.refetch()
    eventsQ.refetch()
    expensesQ.refetch()
    petQ.refetch()
  }

  return (
    <section className="priority-now" aria-labelledby="priority-now-title">
      <div className="priority-now__head">
        <h2 id="priority-now-title">Что важно сейчас</h2>
        {loading && (
          <span className="priority-now__status" role="status">
            Обновляем…
          </span>
        )}
      </div>

      {error ? (
        <div className="load-error">
          <p>Не удалось собрать сводку.</p>
          <button type="button" className="btn btn--ghost btn--sm" onClick={retry}>
            Повторить
          </button>
        </div>
      ) : (
        <div className="priority-now__grid">
          <Link to="/pets" className="priority-stat priority-stat--pet">
            {petNext ? (
              <>
                <span className="priority-stat__value">{petNext.time}</span>
                <span className="priority-stat__label">
                  {ACTIVITY_CATEGORIES[petNext.kind] ?? 'Питомец'}
                  {petNext.overdue ? ' · пора' : ''}
                </span>
                <span className="priority-stat__hint">
                  {PET_DISPLAY_NAME}: {petNext.hint}
                </span>
              </>
            ) : (
              <>
                <span className="priority-stat__value">✓</span>
                <span className="priority-stat__label">{PET_DISPLAY_NAME}</span>
                <span className="priority-stat__hint">План на сегодня выполнен</span>
              </>
            )}
          </Link>

          <Link to="/tasks" className="priority-stat priority-stat--task">
            <span className="priority-stat__value">{openTasks.length}</span>
            <span className="priority-stat__label">{tasksTodayLabel(openTasks.length)}</span>
            {openTasks[0] && <span className="priority-stat__hint">{openTasks[0].title}</span>}
          </Link>

          <Link to="/shopping" className="priority-stat priority-stat--shop">
            <span className="priority-stat__value">{openShopping.length}</span>
            <span className="priority-stat__label">в списке покупок</span>
            {openShopping[0] && <span className="priority-stat__hint">{openShopping[0].title}</span>}
          </Link>

          <Link to="/events" className="priority-stat priority-stat--event">
            {nextEvent ? (
              <>
                <span className="priority-stat__value">{timeLabel(nextEvent.starts_at)}</span>
                <span className="priority-stat__label">{dayLabel(nextEvent.starts_at)}</span>
                <span className="priority-stat__hint">{nextEvent.title}</span>
              </>
            ) : (
              <>
                <span className="priority-stat__value">—</span>
                <span className="priority-stat__label">ближайшее событие</span>
                <span className="priority-stat__hint">Ничего не запланировано</span>
              </>
            )}
          </Link>

          <Link to="/expenses" className="priority-stat priority-stat--money">
            <span className="priority-stat__value">{moneyCompact(expenseSummary.total)}</span>
            <span className="priority-stat__label">за 30 дней</span>
            <span className="priority-stat__hint">Расходы семьи</span>
          </Link>
        </div>
      )}
    </section>
  )
}