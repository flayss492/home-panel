import { NavLink, Outlet } from 'react-router-dom'
import { CalendarDays, CheckSquare, Home, PawPrint, ShoppingBasket, Wallet } from 'lucide-react'
import MoscowClock from '../MoscowClock'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { useShoppingInboxSync } from '../../features/shopping/useShoppingInboxSync'
import { isTelegramMiniApp } from '../../auth/telegramAuth'

// Чтобы добавить раздел — допишите пункт сюда и маршрут в App.jsx
const NAV = [
  { to: '/', label: 'Главная', icon: Home, end: true },
  { to: '/shopping', label: 'Список покупок', icon: ShoppingBasket },
  { to: '/expenses', label: 'Траты', icon: Wallet },
  { to: '/tasks', label: 'Список дел', icon: CheckSquare },
  { to: '/events', label: 'События', icon: CalendarDays },
  { to: '/pets', label: 'Домашний питомец', icon: PawPrint },
]

export default function Layout() {
  const { user } = useCurrentUser()
  useShoppingInboxSync()

  return (
    <div className={`shell${isTelegramMiniApp ? ' shell--tg' : ''}`}>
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
        {user?.name ? (
          <div className="sidebar__user">
            <span className="sidebar__user-label">Вы вошли как</span>
            <span className="sidebar__user-name">{user.name}</span>
          </div>
        ) : null}
      </aside>
      <main id="main" className="content" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  )
}
