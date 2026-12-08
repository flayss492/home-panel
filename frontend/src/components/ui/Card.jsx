import { Link } from 'react-router-dom'

/** Карточка-виджет для главной. accent — CSS-цвет модуля; layout — модификатор сетки. */
export default function Card({ title, to, accent, footer, children, layout }) {
  const layoutClass = layout ? ` widget--${layout}` : ''
  return (
    <section className={`widget${layoutClass}`} style={{ '--module': accent }}>
      <header className="widget__head">
        <span className="widget__marker" aria-hidden />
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