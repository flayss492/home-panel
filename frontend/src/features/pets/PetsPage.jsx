import { useState } from 'react'
import { Bone, ChevronRight, Footprints, Pencil, Stethoscope, Utensils } from 'lucide-react'
import { Empty, FormFeedback, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { fullToday } from '../../lib/format'
import { PET_DISPLAY_NAME, petHome } from './api'
import PetCareSheet from './PetCareSheet'
import PetSettingsModal from './PetSettingsModal'
import PuppyRive from './PuppyRive'
import { formatPetAgeLabel } from './petAge'
import { formatSlotFeeding, formatSlotWalk } from './petSchedule'

function formatKg(n) {
  if (n == null || !Number.isFinite(Number(n))) return '—'
  return `${Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 1 })} кг`
}

function ProgressStatButton({ label, done, total, accent, onClick }) {
  const safeTotal = Math.max(total || 0, 1)
  const pct = Math.min(100, Math.round((done / safeTotal) * 100))
  return (
    <button type="button" className="pet-stat pet-stat--btn" style={{ '--pet-accent': accent }} onClick={onClick}>
      <div className="pet-stat__top">
        <span className="pet-stat__label">
          {label}
          <ChevronRight className="pet-stat__chev" size={16} aria-hidden />
        </span>
        <span className="pet-stat__value">
          <strong>{done}</strong>
          <span className="pet-stat__sep">/</span>
          {total}
        </span>
      </div>
      <div className="pet-stat__bar" role="progressbar" aria-valuenow={done} aria-valuemin={0} aria-valuemax={total}>
        <span className="pet-stat__fill" style={{ width: `${pct}%` }} />
      </div>
    </button>
  )
}

export default function PetsPage() {
  const homeQ = petHome.useHome()
  const updateHome = petHome.useUpdate()
  const logAct = petHome.useLog()
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [sheet, setSheet] = useState({ open: false, kind: null, procedure: null })
  const [logErr, setLogErr] = useState(null)

  const data = homeQ.data

  const logSlot = (category, slotIndex) => {
    setLogErr(null)
    logAct.mutate({ category, slot_index: slotIndex }, { onError: setLogErr })
  }

  const logProcedure = (procedureId) => {
    setLogErr(null)
    logAct.mutate({ category: 'procedure', procedure_id: procedureId }, { onError: setLogErr })
  }

  const feedDone = data?.feeding_slots?.filter((s) => s.done).length ?? 0
  const walkDone = data?.walk_slots?.filter((s) => s.done).length ?? 0
  const ageLabel = formatPetAgeLabel(data)

  return (
    <>
      <PageHead title="Домашний питомец" hint={`${fullToday()} · сброс счётчиков в 00:00 МСК`}>
        <button
          type="button"
          className="btn btn--ghost btn--sm pet-edit-btn"
          onClick={() => setSettingsOpen(true)}
          disabled={!data || homeQ.isLoading}
          aria-label="Изменить параметры"
        >
          <Pencil size={16} />
          Настройки
        </button>
      </PageHead>

      {homeQ.isLoading ? (
        <Loading />
      ) : homeQ.isError ? (
        <LoadError error={homeQ.error} onRetry={() => homeQ.refetch()} />
      ) : !data ? (
        <Empty>Не удалось загрузить профиль питомца.</Empty>
      ) : (
        <div className="pet-page">
          <section className="pet-hero">
            <div className="pet-hero__glow" aria-hidden />
            <p className="pet-hero__tag">наш друг</p>
            <h2 className="pet-hero__name">{PET_DISPLAY_NAME}</h2>
            {ageLabel ? <p className="pet-hero__age">{ageLabel}</p> : null}
            <PuppyRive />
          </section>

          <div className="pet-metrics">
            <ProgressStatButton
              label="Кормления"
              done={feedDone}
              total={data.feedings_per_day}
              accent="#f0a06a"
              onClick={() => setSheet({ open: true, kind: 'feeding', procedure: null })}
            />
            <ProgressStatButton
              label="Прогулки"
              done={walkDone}
              total={data.walks_per_day}
              accent="#7ec8a8"
              onClick={() => setSheet({ open: true, kind: 'walk', procedure: null })}
            />
          </div>

          <section className="pet-plan">
            <h3 className="pet-plan__title">Сегодня по плану</h3>
            <ul className="pet-plan__slots">
              {data.feeding_slots.map((slot) => (
                <li key={`f-${slot.slot_index}`}>
                  <button
                    type="button"
                    className={`pet-plan__chip pet-plan__chip--feed${slot.done ? ' pet-plan__chip--done' : ''}`}
                    disabled={slot.done || logAct.isPending}
                    onClick={() => logSlot('feeding', slot.slot_index)}
                  >
                    <Utensils size={16} aria-hidden />
                    <span>{formatSlotFeeding(slot)}</span>
                  </button>
                </li>
              ))}
              {data.walk_slots.map((slot) => (
                <li key={`w-${slot.slot_index}`}>
                  <button
                    type="button"
                    className={`pet-plan__chip pet-plan__chip--walk${slot.done ? ' pet-plan__chip--done' : ''}`}
                    disabled={slot.done || slot.in_progress || logAct.isPending}
                    onClick={() => logSlot('walk', slot.slot_index)}
                  >
                    <Footprints size={16} aria-hidden />
                    <span>
                      {formatSlotWalk(slot)}
                      {slot.in_progress ? ' · идёт' : ''}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>

          {data.procedures_today.length > 0 ? (
            <section className="pet-proc-today">
              <h3 className="pet-plan__title">Процедуры сегодня</h3>
              <ul className="pet-proc-today__list">
                {data.procedures_today.map((proc) => (
                  <li key={proc.id}>
                    <button
                      type="button"
                      className={`pet-proc-today__row${proc.done ? ' pet-proc-today__row--done' : ''}`}
                      onClick={() => setSheet({ open: true, kind: 'procedure', procedure: proc })}
                    >
                      <Stethoscope size={18} aria-hidden />
                      <span className="pet-proc-today__text">
                        <strong>{proc.time}</strong>
                        <span>{proc.title}</span>
                      </span>
                      <ChevronRight size={18} aria-hidden />
                    </button>
                    {!proc.done ? (
                      <button
                        type="button"
                        className="btn btn--ghost btn--sm pet-proc-today__done"
                        disabled={logAct.isPending}
                        onClick={() => logProcedure(proc.id)}
                      >
                        Сделано
                      </button>
                    ) : (
                      <span className="pet-proc-today__badge">Готово</span>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <div className="pet-cards">
            <article className="pet-card">
              <span className="pet-card__icon" aria-hidden>
                <Bone size={20} />
              </span>
              <span className="pet-card__label">Вес</span>
              <span className="pet-card__value">{formatKg(data.weight_kg)}</span>
            </article>
            <article className="pet-card pet-card--wide">
              <span className="pet-card__icon" aria-hidden>
                <Utensils size={20} />
              </span>
              <span className="pet-card__label">Сделано за день</span>
              <span className="pet-card__value">
                {data.stats.care_done_today}{' '}
                <span className="pet-card__hint">
                  из {data.feedings_per_day + data.walks_per_day} по плану
                </span>
              </span>
            </article>
          </div>

          <section className="pet-commands">
            <h3>Знает команды</h3>
            {data.commands.length === 0 ? (
              <p className="pet-commands__empty">Добавьте команды в настройках.</p>
            ) : (
              <ul className="pet-commands__list">
                {data.commands.map((cmd) => (
                  <li key={cmd}>{cmd}</li>
                ))}
              </ul>
            )}
          </section>

          <FormFeedback error={logErr} />
        </div>
      )}

      <PetCareSheet
        open={sheet.open}
        kind={sheet.kind}
        data={{
          feeding_slots: data?.feeding_slots,
          walk_slots: data?.walk_slots,
          procedure: sheet.procedure,
        }}
        onClose={() => setSheet({ open: false, kind: null, procedure: null })}
      />

      <PetSettingsModal
        open={settingsOpen}
        initial={data}
        busy={updateHome.isPending}
        onClose={() => setSettingsOpen(false)}
        onSave={(payload) =>
          updateHome.mutate(payload, {
            onSuccess: () => setSettingsOpen(false),
          })
        }
      />
    </>
  )
}