import { Link } from 'react-router-dom'

/** Карточка-виджет для главной. accent — CSS-цвет модуля. */
export default function Card({ title, icon: Icon, to, accent, footer, children }) {
  return (
    <section className="widget" style={{ '--accent': accent }}>
      <header className="widget__head">
        <span className="widget__icon">{Icon && <Icon size={18} />}</span>
        <h2>{title}</h2>
        {to && (
          <Link to={to} className="widget__more">
            Открыть
          </Link>
        )}
      </header>
      <div className="widget__body">{children}</div>
      {footer && <footer className="widget__foot">{footer}</footer>}
    </section>
  )
}
