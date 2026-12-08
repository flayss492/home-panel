import { useCurrentUser } from '../hooks/useCurrentUser'
import { fullToday } from '../lib/format'
import TasksWidget from '../features/tasks/TasksWidget'
import ExpensesWidget from '../features/expenses/ExpensesWidget'
import EventsWidget from '../features/events/EventsWidget'
import ShoppingWidget from '../features/shopping/ShoppingWidget'

// Порядок и состав виджетов — здесь. Новый виджет = одна строка.
const WIDGETS = [TasksWidget, ExpensesWidget, EventsWidget, ShoppingWidget]

export default function Dashboard() {
  const { name } = useCurrentUser()
  return (
    <>
      <header className="hero">
        <h1>Привет, {name}</h1>
        <p>{fullToday()}</p>
      </header>
      <div className="grid">
        {WIDGETS.map((W, i) => <W key={i} />)}
      </div>
    </>
  )
}
