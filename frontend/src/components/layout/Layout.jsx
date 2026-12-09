import { NavLink, Outlet } from 'react-router-dom'
import {
  BookOpen,
  CalendarDays,
  CheckSquare,
  Cloud,
  CreditCard,
  Droplets,
  Home,
  PawPrint,
  ShoppingBasket,
  Wallet,
} from 'lucide-react'
import MoscowClock from '../MoscowClock'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { useShoppingInboxSync } from '../../features/shopping/useShoppingInboxSync'
import { useMobileShell } from '../../hooks/useMobileShell'

// Чтобы добавить раздел — допишите пункт сюда и маршрут в App.jsx
const NAV = [
  { to: '/', label: 'Главная', tabLabel: 'Главная', icon: Home, end: true },
  { to: '/shopping', label: 'Список покупок', tabLabel: 'Покупки', icon: ShoppingBasket },
  { to: '/expenses', label: 'Траты', tabLabel: 'Траты', icon: Wallet },
  { to: '/tasks', label: 'Список дел', tabLabel: 'Дела', icon: CheckSquare },
  { to: '/events', label: 'События', tabLabel: 'События', icon: CalendarDays },
  { to: '/pets', label: 'Домашний питомец', tabLabel: 'Питомец', icon: PawPrint },
  { to: '/discount-cards', label: 'Скидочные карты', tabLabel: 'Карты', icon: CreditCard },
  { to: '/utilities', label: 'Коммунальные платежи', tabLabel: 'Коммуналка', icon: Droplets },
  { to: '/recipes', label: 'Рецепты', tabLabel: 'Рецепты', icon: BookOpen },
  { to: '/cloud-files', label: 'Облачные файлы', tabLabel: 'Файлы', icon: Cloud },
]

function NavItems({ variant }) {
  return NAV.map(({ to, label, tabLabel, icon: Icon, end }) => (
    <NavLink
      key={to}
      to={to}
      end={end}
      className={variant === 'tab' ? 'tabbar__link' : 'nav-link'}
      aria-label={label}
    >
      <Icon size={variant === 'tab' ? 22 : 19} aria-hidden />
      <span className="nav-link__text">{variant === 'tab' ? tabLabel : label}</span>
    </NavLink>
  ))
}

export default function Layout() {
  const { user } = useCurrentUser()
  const { mobileShell, isTelegramClient } = useMobileShell()
  useShoppingInboxSync()

  if (mobileShell) {
    return (
      <div
        className={`shell shell--mobile${isTelegramClient ? ' shell--tg' : ''}`}
      >
        <a href="#main" className="skip-link">
          К содержимому
        </a>
        <header className="mobile-top">
          <div className="mobile-top__row">
            <div className="brand">Семейный хаб</div>
            <MoscowClock className="moscow-clock" />
          </div>
          {user?.name ? (
            <p className="mobile-top__user">Вы вошли как {user.name}</p>
          ) : null}
        </header>
        <main id="main" className="content content--mobile" tabIndex={-1}>
          <Outlet />
        </main>
        <nav className="tabbar tabbar--scroll" aria-label="Разделы">
          <div className="tabbar__track">
            <NavItems variant="tab" />
          </div>
        </nav>
      </div>
    )
  }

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
          <NavItems variant="sidebar" />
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