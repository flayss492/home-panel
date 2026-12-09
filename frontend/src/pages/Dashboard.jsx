import { useCurrentUser } from '../hooks/useCurrentUser'
import MoscowClock from '../components/MoscowClock'
import { fullToday } from '../lib/format'
import PriorityNow from '../components/dashboard/PriorityNow'
import TasksWidget from '../features/tasks/TasksWidget'
import ExpensesWidget from '../features/expenses/ExpensesWidget'
import EventsWidget from '../features/events/EventsWidget'
import ShoppingWidget from '../features/shopping/ShoppingWidget'
import PetsWidget from '../features/pets/PetsWidget'
import UtilitiesWidget from '../features/utilities/UtilitiesWidget'

export default function Dashboard() {
  const { user } = useCurrentUser()
  const name = user?.name ?? 'Гость'
  return (
    <>
      <header className="hero hero--compact">
        <h1>Привет, {name}</h1>
        <p className="hero__meta">
          <span className="hero__date">{fullToday()}</span>
          <MoscowClock large />
        </p>
      </header>
      <PriorityNow />
      <div className="grid grid--dash">
        <ExpensesWidget />
        <TasksWidget />
        <EventsWidget />
        <ShoppingWidget />
        <PetsWidget />
        <UtilitiesWidget />
      </div>
    </>
  )
}
