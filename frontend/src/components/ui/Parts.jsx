import { Check, Trash2 } from 'lucide-react'

export function Empty({ children }) {
  return <p className="empty">{children}</p>
}

export function PageHead({ title, hint, children }) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {hint && <p>{hint}</p>}
      </div>
      {children}
    </div>
  )
}

/** Строка списка с галочкой. Без onToggle — просто строка с удалением. */
export function Row({ checked, onToggle, title, meta, aside, onDelete }) {
  return (
    <li className={`row ${checked ? 'row--done' : ''}`}>
      {onToggle && (
        <button
          className="row__check"
          onClick={onToggle}
          aria-label={checked ? 'Вернуть в список' : 'Отметить выполненным'}
          aria-pressed={!!checked}
        >
          {checked && <Check size={14} strokeWidth={3} />}
        </button>
      )}
      <div className="row__text">
        <span className="row__title">{title}</span>
        {meta && <span className="row__meta">{meta}</span>}
      </div>
      {aside && <span className="row__aside">{aside}</span>}
      {onDelete && (
        <button className="icon-btn" onClick={onDelete} aria-label="Удалить">
          <Trash2 size={16} />
        </button>
      )}
    </li>
  )
}
