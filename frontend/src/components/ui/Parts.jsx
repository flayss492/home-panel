import { Check, Trash2 } from 'lucide-react'
import { userMessageForError } from '../../lib/apiError'

export function Empty({ children }) {
  return <p className="empty">{children}</p>
}

export function Loading({ children = 'Загрузка…' }) {
  return (
    <p className="loading" role="status" aria-live="polite">
      {children}
    </p>
  )
}

export function LoadError({ error, children, onRetry }) {
  const message = children ?? userMessageForError(error) ?? 'Не удалось загрузить данные.'
  return (
    <div className="load-error" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button type="button" className="btn btn--ghost btn--sm" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  )
}

export function FormFeedback({ error }) {
  if (!error) return null
  return (
    <p className="form-feedback form-feedback--error" role="alert">
      {userMessageForError(error)}
    </p>
  )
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
export function Row({ checked, onToggle, title, meta, metaClassName, aside, onDelete, busy, footer }) {
  return (
    <li className={`row ${checked ? 'row--done' : ''}`}>
      {onToggle && (
        <button
          type="button"
          className="row__check"
          onClick={onToggle}
          disabled={busy}
          aria-label={checked ? 'Вернуть в список' : 'Отметить выполненным'}
          aria-pressed={!!checked}
        >
          {checked && <Check size={14} strokeWidth={3} />}
        </button>
      )}
      <div className="row__text">
        <span className="row__title">{title}</span>
        {meta && <span className={metaClassName ? `row__meta ${metaClassName}` : 'row__meta'}>{meta}</span>}
      </div>
      {aside && <span className="row__aside">{aside}</span>}
      {onDelete && (
        <button type="button" className="icon-btn" onClick={onDelete} disabled={busy} aria-label="Удалить">
          <Trash2 size={16} />
        </button>
      )}
      {footer ? <div className="row__footer">{footer}</div> : null}
    </li>
  )
}
