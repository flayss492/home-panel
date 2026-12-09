import { X } from 'lucide-react'
import { formatSlotFeeding, formatSlotWalk, procedureWeekdaysLabel } from './petSchedule'

const TITLES = {
  feeding: 'Кормление',
  walk: 'Прогулки',
  procedure: 'Процедура',
}

export default function PetCareSheet({ open, kind, data, onClose }) {
  if (!open || !kind) return null

  return (
    <div className="pet-modal" role="presentation" onClick={onClose}>
      <div
        className="pet-modal__panel pet-care-sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="pet-care-sheet-title"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="pet-modal__head">
          <h2 id="pet-care-sheet-title">{TITLES[kind] ?? 'Уход'}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Закрыть">
            <X size={18} />
          </button>
        </header>

        {kind === 'feeding' && data?.feeding_slots ? (
          <ul className="pet-care-sheet__list">
            {data.feeding_slots.map((slot) => (
              <li key={slot.slot_index} className={slot.done ? 'pet-care-sheet__row--done' : ''}>
                <span>{formatSlotFeeding(slot)}</span>
                <span className="pet-care-sheet__state">{slot.done ? 'Сделано' : 'По плану'}</span>
              </li>
            ))}
          </ul>
        ) : null}

        {kind === 'walk' && data?.walk_slots ? (
          <ul className="pet-care-sheet__list">
            {data.walk_slots.length === 0 ? (
              <li className="pet-care-sheet__empty">Прогулки не запланированы.</li>
            ) : (
              data.walk_slots.map((slot) => (
                <li key={slot.slot_index} className={slot.done ? 'pet-care-sheet__row--done' : ''}>
                  <span>{formatSlotWalk(slot)}</span>
                  <span className="pet-care-sheet__state">{walkState(slot)}</span>
                </li>
              ))
            )}
          </ul>
        ) : null}

        {kind === 'procedure' && data?.procedure ? (
          <ProcedureBody proc={data.procedure} />
        ) : null}
      </div>
    </div>
  )
}

function walkState(slot) {
  if (slot.in_progress) return 'Идёт'
  if (!slot.done) return 'По плану'
  const parts = ['Сделано']
  if (slot.walker_name) parts.push(slot.walker_name)
  if (slot.walked_min != null) parts.push(`${slot.walked_min} мин`)
  return parts.join(' · ')
}

function ProcedureBody({ proc }) {
  return (
    <div className="pet-care-sheet__proc">
      <p className="pet-care-sheet__proc-time">
        Сегодня в <strong>{proc.time}</strong> · {procedureWeekdaysLabel(proc)}
      </p>
      <h3 className="pet-care-sheet__proc-title">{proc.title}</h3>
      {proc.description ? (
        <p className="pet-care-sheet__proc-desc">{proc.description}</p>
      ) : (
        <p className="pet-care-sheet__proc-desc pet-care-sheet__empty">Описание не задано.</p>
      )}
    </div>
  )
}