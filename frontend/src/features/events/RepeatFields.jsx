import {
  REPEAT_OPTIONS,
  WEEKDAYS,
  dateFromLocalInput,
  weekdayFromLocalInput,
} from './eventRepeat'

export default function RepeatFields({
  id,
  value,
  onChange,
  startsAt,
  disabled = false,
}) {
  const repeat = value.repeat || 'none'
  const weekdays = value.repeat_weekdays ?? []
  const startDate = dateFromLocalInput(startsAt)

  const setRepeat = (next) => {
    const patch = { ...value, repeat: next }
    if (next === 'weekdays' && weekdays.length === 0) {
      patch.repeat_weekdays = [weekdayFromLocalInput(startsAt)]
    }
    if (next !== 'weekdays') patch.repeat_weekdays = []
    if (next === 'none') patch.repeat_until = ''
    onChange(patch)
  }

  const toggleDay = (dayId) => {
    const has = weekdays.includes(dayId)
    const next = has ? weekdays.filter((d) => d !== dayId) : [...weekdays, dayId].sort((a, b) => a - b)
    onChange({ ...value, repeat: 'weekdays', repeat_weekdays: next })
  }

  return (
    <div className="repeat-fields">
      <label className="repeat-fields__label" htmlFor={id}>
        Повтор
      </label>
      <select
        id={id}
        value={repeat}
        disabled={disabled}
        onChange={(e) => setRepeat(e.target.value)}
      >
        {REPEAT_OPTIONS.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
      {repeat === 'weekdays' ? (
        <div className="repeat-fields__weekdays" role="group" aria-label="Дни недели">
          {WEEKDAYS.map((day) => {
            const on = weekdays.includes(day.id)
            return (
              <button
                key={day.id}
                type="button"
                className={`repeat-fields__day${on ? ' repeat-fields__day--on' : ''}`}
                aria-pressed={on}
                disabled={disabled}
                onClick={() => toggleDay(day.id)}
              >
                {day.label}
              </button>
            )
          })}
        </div>
      ) : null}
      {repeat !== 'none' ? (
        <label className="repeat-fields__until">
          <span>Повторять до</span>
          <input
            type="date"
            value={value.repeat_until || ''}
            min={startDate || undefined}
            disabled={disabled}
            onChange={(e) => onChange({ ...value, repeat_until: e.target.value })}
          />
        </label>
      ) : null}
      {repeat !== 'none' ? (
        <p className="repeat-fields__hint">
          {value.repeat_until ? 'После этой даты событие больше не появится.' : 'Без даты повтор не заканчивается.'}
        </p>
      ) : null}
    </div>
  )
}
