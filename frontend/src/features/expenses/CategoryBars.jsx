import { ChevronRight } from 'lucide-react'
import { money } from '../../lib/format'
import { CATEGORIES } from './api'

export default function CategoryBars({ cats, total, limit, selectedKey, onSelect }) {
  const shown = limit ? cats.slice(0, limit) : cats
  return (
    <ul className="bars">
      {shown.map(([key, sum]) => {
        const selected = selectedKey === key
        const interactive = Boolean(onSelect)
        const label = (
          <>
            <div className="bars__label">
              <span>{CATEGORIES[key] ?? key}</span>
              <span>{money(sum)}</span>
            </div>
            <div className="bars__track">
              <div
                className="bars__fill"
                style={{ width: total > 0 ? `${(sum / total) * 100}%` : '0%' }}
              />
            </div>
          </>
        )
        return (
          <li key={key}>
            {interactive ? (
              <button
                type="button"
                className={`bars__btn${selected ? ' bars__btn--on' : ''}`}
                onClick={() => onSelect(key)}
                aria-pressed={selected}
              >
                {label}
                <ChevronRight className="bars__chev" size={18} aria-hidden />
              </button>
            ) : (
              label
            )}
          </li>
        )
      })}
    </ul>
  )
}