import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { FormFeedback } from '../../components/ui/Parts'

export default function PetSettingsModal({ open, initial, busy, onClose, onSave }) {
  const [form, setForm] = useState({
    weight_kg: '',
    portion_weight_g: '',
    feedings_per_day: '2',
    walks_per_day: '2',
    commandsText: '',
  })
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!open || !initial) return
    setForm({
      weight_kg: initial.weight_kg != null ? String(initial.weight_kg) : '',
      portion_weight_g: initial.portion_weight_g != null ? String(initial.portion_weight_g) : '',
      feedings_per_day: String(initial.feedings_per_day ?? 2),
      walks_per_day: String(initial.walks_per_day ?? 2),
      commandsText: (initial.commands ?? []).join('\n'),
    })
    setError(null)
  }, [open, initial])

  if (!open) return null

  const submit = (e) => {
    e.preventDefault()
    const feedings = Number(form.feedings_per_day)
    const walks = Number(form.walks_per_day)
    const weight = form.weight_kg === '' ? null : Number(String(form.weight_kg).replace(',', '.'))
    const portion = form.portion_weight_g === '' ? null : Number(String(form.portion_weight_g).replace(',', '.'))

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

    const commands = form.commandsText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)

    setError(null)
    onSave({
      weight_kg: weight,
      portion_weight_g: portion,
      feedings_per_day: feedings,
      walks_per_day: walks,
      commands,
    })
  }

  return (
    <div className="pet-modal" role="presentation" onClick={onClose}>
      <div
        className="pet-modal__panel"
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
          <label className="pet-field">
            <span>Вес собаки, кг</span>
            <input
              inputMode="decimal"
              value={form.weight_kg}
              onChange={(e) => setForm({ ...form, weight_kg: e.target.value })}
              placeholder="12,5"
            />
          </label>

          <label className="pet-field">
            <span>Порция корма, г</span>
            <input
              inputMode="decimal"
              value={form.portion_weight_g}
              onChange={(e) => setForm({ ...form, portion_weight_g: e.target.value })}
              placeholder="150"
            />
          </label>

          <div className="pet-modal__row">
            <label className="pet-field">
              <span>Кормлений в день</span>
              <input
                type="number"
                min={1}
                max={12}
                value={form.feedings_per_day}
                onChange={(e) => setForm({ ...form, feedings_per_day: e.target.value })}
              />
            </label>
            <label className="pet-field">
              <span>Прогулок в день</span>
              <input
                type="number"
                min={0}
                max={12}
                value={form.walks_per_day}
                onChange={(e) => setForm({ ...form, walks_per_day: e.target.value })}
              />
            </label>
          </div>

          <label className="pet-field">
            <span>Команды (по одной в строке)</span>
            <textarea
              rows={6}
              value={form.commandsText}
              onChange={(e) => setForm({ ...form, commandsText: e.target.value })}
              placeholder={'Сидеть\nЛежать'}
            />
          </label>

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