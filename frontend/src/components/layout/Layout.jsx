import { NavLink, Outlet } from 'react-router-dom'
import { CalendarDays, CheckSquare, Home, ShoppingBasket, Wallet } from 'lucide-react'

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
      <aside className="sidebar">
        <div className="brand">Семейный хаб</div>
        <nav>
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className="nav-link">
              <Icon size={19} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
