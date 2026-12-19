import { useEffect, useState } from 'react'
import { Plus, Trash2, X } from 'lucide-react'
import NotifyFields from '../../components/ui/NotifyFields'
import { FormFeedback } from '../../components/ui/Parts'
import {
  WEEKDAYS,
  defaultFeedingSlots,
  defaultWalkSlots,
  resizeFeedingSlots,
  resizeWalkSlots,
} from './petSchedule'
import { birthDateToInputValue } from './petAge'

function newProcedure() {
  return {
    id: crypto.randomUUID(),
    title: '',
    description: '',
    schedule_type: 'daily',
    weekdays: [0, 2, 4],
    time: '15:00',
    notify_enabled: false,
    notify_24h: false,
    notify_1h: false,
    notify_5m: false,
  }
}

export default function PetSettingsModal({ open, initial, busy, onClose, onSave }) {
  const [form, setForm] = useState({
    birth_date: '',
    weight_kg: '',
    portion_weight_g: '',
    feedings_per_day: '2',
    walks_per_day: '2',
    feeding_schedule: [],
    walk_schedule: [],
    procedures: [],
    commandsText: '',
  })
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!open || !initial) return
    const portion = initial.portion_weight_g ?? 150
    setForm({
      birth_date: birthDateToInputValue(initial.birth_date),
      weight_kg: initial.weight_kg != null ? String(initial.weight_kg) : '',
      portion_weight_g: initial.portion_weight_g != null ? String(initial.portion_weight_g) : '',
      feedings_per_day: String(initial.feedings_per_day ?? 2),
      walks_per_day: String(initial.walks_per_day ?? 2),
      feeding_schedule:
        initial.feeding_slots?.map(({ time, grams }) => ({ time, grams })) ??
        defaultFeedingSlots(initial.feedings_per_day ?? 2, portion),
      walk_schedule:
        initial.walk_slots?.map(({ time, duration_min }) => ({ time, duration_min })) ??
        defaultWalkSlots(initial.walks_per_day ?? 2),
      procedures: (initial.procedures ?? []).map((p) => ({ ...p, weekdays: [...(p.weekdays ?? [])] })),
      commandsText: (initial.commands ?? []).join('\n'),
    })
    setError(null)
  }, [open, initial])

  if (!open) return null

  const feedingsCount = Number(form.feedings_per_day)
  const walksCount = Number(form.walks_per_day)

  const setFeedingsCount = (val) => {
    const count = val
    setForm((prev) => ({
      ...prev,
      feedings_per_day: count,
      feeding_schedule: resizeFeedingSlots(prev.feeding_schedule, count, prev.portion_weight_g || 150),
    }))
  }

  const setWalksCount = (val) => {
    setForm((prev) => ({
      ...prev,
      walks_per_day: val,
      walk_schedule: resizeWalkSlots(prev.walk_schedule, val),
    }))
  }

  const updateFeedSlot = (index, patch) => {
    setForm((prev) => ({
      ...prev,
      feeding_schedule: prev.feeding_schedule.map((s, i) => (i === index ? { ...s, ...patch } : s)),
    }))
  }

  const updateWalkSlot = (index, patch) => {
    setForm((prev) => ({
      ...prev,
      walk_schedule: prev.walk_schedule.map((s, i) => (i === index ? { ...s, ...patch } : s)),
    }))
  }

  const updateProcedure = (index, patch) => {
    setForm((prev) => ({
      ...prev,
      procedures: prev.procedures.map((p, i) => (i === index ? { ...p, ...patch } : p)),
    }))
  }

  const toggleWeekday = (procIndex, dayId) => {
    setForm((prev) => ({
      ...prev,
      procedures: prev.procedures.map((p, i) => {
        if (i !== procIndex) return p
        const has = p.weekdays.includes(dayId)
        const weekdays = has ? p.weekdays.filter((d) => d !== dayId) : [...p.weekdays, dayId].sort()
        return { ...p, weekdays }
      }),
    }))
  }

  const submit = (e) => {
    e.preventDefault()
    const feedings = Number(form.feedings_per_day)
    const walks = Number(form.walks_per_day)
    const weight = form.weight_kg === '' ? null : Number(String(form.weight_kg).replace(',', '.'))
    const portion = form.portion_weight_g === '' ? null : Number(String(form.portion_weight_g).replace(',', '.'))

    let birthDate = null
    if (form.birth_date) {
      birthDate = form.birth_date
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      const birth = new Date(`${form.birth_date}T12:00:00`)
      if (Number.isNaN(birth.getTime())) {
        setError(new Error('Укажите корректную дату рождения.'))
        return
      }
      if (birth > today) {
        setError(new Error('Дата рождения не может быть в будущем.'))
        return
      }
    }

    if (form.weight_kg !== '' && !(weight > 0)) {
      setError(new Error('Укажите корректный вес собаки.'))
      return
    }
    if (form.portion_weight_g !== '' && !(portion > 0)) {
      setError(new Error('Укажите корректный вес порции.'))
      return
    }
    if (!Number.isInteger(feedings) || feedings < 1 || feedings > 12) {
      setError(new Error('Кормлений в день — от 1 до 12.'))
      return
    }
    if (!Number.isInteger(walks) || walks < 0 || walks > 12) {
      setError(new Error('Прогулок в день — от 0 до 12.'))
      return
    }
    if (form.feeding_schedule.length !== feedings) {
      setError(new Error('Заполните расписание кормлений.'))
      return
    }
    if (form.walk_schedule.length !== walks) {
      setError(new Error('Заполните расписание прогулок.'))
      return
    }

    for (const p of form.procedures) {
      if (!p.title.trim()) {
        setError(new Error('У каждой процедуры должно быть название.'))
        return
      }
      if (p.schedule_type === 'weekly' && p.weekdays.length === 0) {
        setError(new Error(`Выберите дни недели для «${p.title.trim()}».`))
        return
      }
    }

    const commands = form.commandsText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)

    setError(null)
    onSave({
      birth_date: birthDate,
      weight_kg: weight,
      portion_weight_g: portion,
      feedings_per_day: feedings,
      walks_per_day: walks,
      feeding_schedule: form.feeding_schedule.map((s) => ({
        time: s.time,
        grams: s.grams === '' || s.grams == null ? null : Number(s.grams),
      })),
      walk_schedule: form.walk_schedule.map((s) => ({
        time: s.time,
        duration_min: s.duration_min === '' || s.duration_min == null ? null : Number(s.duration_min),
      })),
      procedures: form.procedures.map((p) => ({
        id: p.id,
        title: p.title.trim(),
        description: p.description.trim(),
        schedule_type: p.schedule_type,
        weekdays: p.schedule_type === 'weekly' ? p.weekdays : [],
        time: p.time,
        notify_enabled: !!p.notify_enabled,
        notify_24h: !!p.notify_24h,
        notify_1h: !!p.notify_1h,
        notify_5m: !!p.notify_5m,
      })),
      commands,
    })
  }

  return (
    <div className="pet-modal" role="presentation" onClick={onClose}>
      <div
        className="pet-modal__panel pet-modal__panel--wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="pet-settings-title"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="pet-modal__head">
          <h2 id="pet-settings-title">Параметры Феди</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Закрыть">
            <X size={18} />
          </button>
        </header>

        <form className="pet-modal__form" onSubmit={submit}>
          <section className="pet-settings-section">
            <h3 className="pet-settings-section__title">Основное</h3>
            <label className="pet-field">
              <span>Дата рождения</span>
              <div className="pet-birth-row">
                <input
                  type="date"
                  value={form.birth_date}
                  onChange={(e) => setForm({ ...form, birth_date: e.target.value })}
                  max={new Date().toISOString().slice(0, 10)}
                  aria-label="Дата рождения питомца"
                />
                {form.birth_date ? (
                  <button
                    type="button"
                    className="btn btn--ghost btn--sm"
                    onClick={() => setForm({ ...form, birth_date: '' })}
                  >
                    Очистить
                  </button>
                ) : null}
              </div>
              <span className="pet-field__hint">День, месяц и год — возраст покажем на главной странице питомца.</span>
            </label>
            <div className="pet-modal__row">
              <label className="pet-field">
                <span>Вес, кг</span>
                <input
                  inputMode="decimal"
                  value={form.weight_kg}
                  onChange={(e) => setForm({ ...form, weight_kg: e.target.value })}
                  placeholder="12,5"
                />
              </label>
              <label className="pet-field">
                <span>Порция по умолчанию, г</span>
                <input
                  inputMode="decimal"
                  value={form.portion_weight_g}
                  onChange={(e) => setForm({ ...form, portion_weight_g: e.target.value })}
                  placeholder="150"
                />
              </label>
            </div>
            <div className="pet-modal__row">
              <label className="pet-field">
                <span>Кормлений в день</span>
                <input
                  type="number"
                  min={1}
                  max={12}
                  value={form.feedings_per_day}
                  onChange={(e) => setFeedingsCount(e.target.value)}
                />
              </label>
              <label className="pet-field">
                <span>Прогулок в день</span>
                <input
                  type="number"
                  min={0}
                  max={12}
                  value={form.walks_per_day}
                  onChange={(e) => setWalksCount(e.target.value)}
                />
              </label>
            </div>
          </section>

          <section className="pet-settings-section">
            <h3 className="pet-settings-section__title">Расписание кормлений</h3>
            <p className="pet-settings-section__hint">
              Напоминание в Telegram в момент кормления, с кнопкой «Выполнено».
            </p>
            <ul className="pet-slot-editor">
              {form.feeding_schedule.map((slot, i) => (
                <li key={i}>
                  <span className="pet-slot-editor__num">{i + 1}</span>
                  <input
                    type="time"
                    value={slot.time}
                    onChange={(e) => updateFeedSlot(i, { time: e.target.value })}
                    aria-label={`Время кормления ${i + 1}`}
                  />
                  <input
                    inputMode="decimal"
                    className="pet-slot-editor__grams"
                    value={slot.grams ?? ''}
                    onChange={(e) => updateFeedSlot(i, { grams: e.target.value })}
                    placeholder="г"
                    aria-label={`Граммы кормления ${i + 1}`}
                  />
                </li>
              ))}
            </ul>
          </section>

          <section className="pet-settings-section">
            <h3 className="pet-settings-section__title">Расписание прогулок</h3>
            <p className="pet-settings-section__hint">
              Напоминание в Telegram в момент прогулки: в сообщении кнопка «Выполнено», как у кормления.
            </p>
            {form.walk_schedule.length === 0 ? (
              <p className="pet-settings-section__hint">Прогулки отключены — укажите число больше нуля.</p>
            ) : (
              <ul className="pet-slot-editor">
                {form.walk_schedule.map((slot, i) => (
                  <li key={i}>
                    <span className="pet-slot-editor__num">{i + 1}</span>
                    <input
                      type="time"
                      value={slot.time}
                      onChange={(e) => updateWalkSlot(i, { time: e.target.value })}
                      aria-label={`Время прогулки ${i + 1}`}
                    />
                    <input
                      type="number"
                      min={1}
                      max={600}
                      className="pet-slot-editor__grams"
                      value={slot.duration_min ?? ''}
                      onChange={(e) => updateWalkSlot(i, { duration_min: e.target.value })}
                      placeholder="мин"
                      aria-label={`Длительность прогулки ${i + 1}`}
                    />
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="pet-settings-section">
            <ProceduresSectionHeader
              onAdd={() => setForm((prev) => ({ ...prev, procedures: [...prev.procedures, newProcedure()] }))}
            />
            {form.procedures.length === 0 ? (
              <p className="pet-settings-section__hint">Например: капли, чистка зубов, витамины.</p>
            ) : (
              <ul className="pet-proc-editor">
                {form.procedures.map((proc, index) => (
                  <li key={proc.id} className="pet-proc-editor__card">
                    <ProcedureCardFields
                      proc={proc}
                      index={index}
                      onChange={updateProcedure}
                      onToggleWeekday={toggleWeekday}
                      onRemove={() =>
                        setForm((prev) => ({
                          ...prev,
                          procedures: prev.procedures.filter((_, i) => i !== index),
                        }))
                      }
                    />
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="pet-settings-section">
            <h3 className="pet-settings-section__title">Команды</h3>
            <label className="pet-field">
              <span>По одной в строке</span>
              <textarea
                rows={4}
                value={form.commandsText}
                onChange={(e) => setForm({ ...form, commandsText: e.target.value })}
                placeholder={'Сидеть\nЛежать'}
              />
            </label>
          </section>

          <FormFeedback error={error} />

          <div className="pet-modal__actions">
            <button type="button" className="btn btn--ghost" onClick={onClose}>
              Отмена
            </button>
            <button type="submit" className="btn" disabled={busy}>
              Сохранить
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function ProceduresSectionHeader({ onAdd }) {
  return (
    <div className="pet-settings-section__head">
      <h3 className="pet-settings-section__title">Процедуры</h3>
      <button type="button" className="btn btn--ghost btn--sm" onClick={onAdd}>
        <Plus size={14} /> Добавить
      </button>
    </div>
  )
}

function ProcedureCardFields({ proc, index, onChange, onToggleWeekday, onRemove }) {
  return (
    <>
      <div className="pet-proc-editor__head">
        <input
          value={proc.title}
          onChange={(e) => onChange(index, { title: e.target.value })}
          placeholder="Название"
          aria-label="Название процедуры"
        />
        <button type="button" className="icon-btn" onClick={onRemove} aria-label="Удалить процедуру">
          <Trash2 size={16} />
        </button>
      </div>
      <textarea
        rows={2}
        value={proc.description}
        onChange={(e) => onChange(index, { description: e.target.value })}
        placeholder="Что делать"
        aria-label="Описание процедуры"
      />
      <div className="pet-modal__row">
        <label className="pet-field">
          <span>Частота</span>
          <select
            value={proc.schedule_type}
            onChange={(e) => onChange(index, { schedule_type: e.target.value })}
          >
            <option value="daily">Каждый день</option>
            <option value="weekly">По дням недели</option>
          </select>
        </label>
        <label className="pet-field">
          <span>Время (МСК)</span>
          <input
            type="time"
            value={proc.time}
            onChange={(e) => onChange(index, { time: e.target.value })}
          />
        </label>
      </div>
      {proc.schedule_type === 'weekly' ? (
        <div className="pet-weekdays" role="group" aria-label="Дни недели">
          {WEEKDAYS.map((d) => (
            <button
              key={d.id}
              type="button"
              className={`pet-weekdays__btn${proc.weekdays.includes(d.id) ? ' pet-weekdays__btn--on' : ''}`}
              aria-pressed={proc.weekdays.includes(d.id)}
              onClick={() => onToggleWeekday(index, d.id)}
            >
              {d.label}
            </button>
          ))}
        </div>
      ) : null}
      <NotifyFields
        id={`proc-notify-${proc.id}`}
        value={proc}
        onChange={(next) => onChange(index, next)}
        hideLeads
        hint="Сообщение придёт в момент процедуры, с кнопкой «Выполнено»."
      />
    </>
  )
}