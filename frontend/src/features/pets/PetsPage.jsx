import { useState } from 'react'
import { Bone, Footprints, Pencil, Utensils } from 'lucide-react'
import { Empty, FormFeedback, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { fullToday } from '../../lib/format'
import { PET_DISPLAY_NAME, petHome } from './api'
import PetSettingsModal from './PetSettingsModal'
import PuppyRive from './PuppyRive'

function formatKg(n) {
  if (n == null || !Number.isFinite(Number(n))) return '—'
  return `${Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 1 })} кг`
}

function formatG(n) {
  if (n == null || !Number.isFinite(Number(n))) return '—'
  return `${Math.round(Number(n))} г`
}

function ProgressStat({ label, done, total, accent }) {
  const safeTotal = Math.max(total || 0, 1)
  const pct = Math.min(100, Math.round((done / safeTotal) * 100))
  return (
    <div className="pet-stat" style={{ '--pet-accent': accent }}>
      <div className="pet-stat__top">
        <span className="pet-stat__label">{label}</span>
        <span className="pet-stat__value">
          <strong>{done}</strong>
          <span className="pet-stat__sep">/</span>
          {total}
        </span>
      </div>
      <div className="pet-stat__bar" role="progressbar" aria-valuenow={done} aria-valuemin={0} aria-valuemax={total}>
        <span className="pet-stat__fill" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function PetsPage() {
  const homeQ = petHome.useHome()
  const updateHome = petHome.useUpdate()
  const logAct = petHome.useLog()
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [logErr, setLogErr] = useState(null)

  const data = homeQ.data

  const logQuick = (category) => {
    setLogErr(null)
    logAct.mutate({ category }, { onError: setLogErr })
  }

  return (
    <>
      <PageHead title="Домашний питомец" hint={fullToday()}>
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
            <PuppyRive />

            <div className="pet-hero__feed">
              <Utensils size={18} aria-hidden />
              <span>
                Кормления сегодня:{' '}
                <strong>
                  {data.stats.feedings_today} / {data.feedings_per_day}
                </strong>
              </span>
            </div>
          </section>

          <div className="pet-metrics">
            <ProgressStat
              label="Кормления"
              done={data.stats.feedings_today}
              total={data.feedings_per_day}
              accent="#f0a06a"
            />
            <ProgressStat
              label="Прогулки"
              done={data.stats.walks_today}
              total={data.walks_per_day}
              accent="#7ec8a8"
            />
          </div>

          <div className="pet-cards">
            <article className="pet-card">
              <span className="pet-card__icon" aria-hidden>
                <Bone size={20} />
              </span>
              <span className="pet-card__label">Вес</span>
              <span className="pet-card__value">{formatKg(data.weight_kg)}</span>
            </article>
            <article className="pet-card">
              <span className="pet-card__icon" aria-hidden>
                <Utensils size={20} />
              </span>
              <span className="pet-card__label">Порция</span>
              <span className="pet-card__value">{formatG(data.portion_weight_g)}</span>
            </article>
            <article className="pet-card pet-card--wide">
              <span className="pet-card__icon" aria-hidden>
                <Footprints size={20} />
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

          <div className="pet-actions">
            <button
              type="button"
              className="btn pet-action pet-action--feed"
              disabled={logAct.isPending}
              onClick={() => logQuick('feeding')}
            >
              <Utensils size={18} />
              Отметить кормление
            </button>
            <button
              type="button"
              className="btn pet-action pet-action--walk"
              disabled={logAct.isPending}
              onClick={() => logQuick('walk')}
            >
              <Footprints size={18} />
              Отметить прогулку
            </button>
          </div>
          <FormFeedback error={logErr} />
        </div>
      )}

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