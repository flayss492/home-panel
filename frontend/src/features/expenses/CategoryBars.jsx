import { money } from '../../lib/format'
import { CATEGORIES } from './api'

export default function CategoryBars({ cats, total, limit }) {
  const shown = limit ? cats.slice(0, limit) : cats
  return (
    <ul className="bars">
      {shown.map(([key, sum]) => (
        <li key={key}>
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
        </li>
      ))}
    </ul>
  )
}
