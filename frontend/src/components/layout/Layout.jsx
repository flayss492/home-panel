import { NavLink, Outlet } from 'react-router-dom'
import { CalendarDays, CheckSquare, Home, ShoppingBasket, Wallet } from 'lucide-react'
import MoscowClock from '../MoscowClock'

// Чтобы добавить раздел — допишите пункт сюда и маршрут в App.jsx
const NAV = [
  { to: '/', label: 'Главная', icon: Home, end: true },
  { to: '/shopping', label: 'Список покупок', icon: ShoppingBasket },
  { to: '/expenses', label: 'Траты', icon: Wallet },
  { to: '/tasks', label: 'Список дел', icon: CheckSquare },
  { to: '/events', label: 'События', icon: CalendarDays },
]

export default function Layout() {
  return (
    <div className="shell">
      <a href="#main" className="skip-link">
        К содержимому
      </a>
      <aside className="sidebar" aria-label="Навигация приложения">
        <div className="sidebar__head">
          <div className="brand">Семейный хаб</div>
          <MoscowClock className="moscow-clock moscow-clock--sidebar" />
        </div>
        <nav aria-label="Разделы">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className="nav-link" aria-label={label}>
              <Icon size={19} aria-hidden />
              <span className="nav-link__text">{label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <main id="main" className="content" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  )
}
