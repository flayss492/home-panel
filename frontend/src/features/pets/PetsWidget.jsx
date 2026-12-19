import { useState } from 'react'
import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading } from '../../components/ui/Parts'
import { PET_DISPLAY_NAME, petHome } from './api'
import { formatPetAgeLabel } from './petAge'
import PetCareSheet from './PetCareSheet'

export default function PetsWidget() {
  const { data, isLoading, isError, error, refetch } = petHome.useHome()
  const [sheet, setSheet] = useState({ open: false, kind: null })
  const ageLabel = formatPetAgeLabel(data)

  return (
    <>
      <Card title="Домашний питомец" to="/pets" accent="#e8a87c" layout="narrow">
        {isLoading ? (
          <Loading />
        ) : isError ? (
          <LoadError error={error} onRetry={() => refetch()} />
        ) : !data ? (
          <Empty>Откройте раздел питомца.</Empty>
        ) : (
          <div className="pets-widget pets-widget--fedya">
            <div className="pets-widget__head">
              <div className="pets-widget__title">
                <span className="pets-widget__name">{PET_DISPLAY_NAME}</span>
                {ageLabel ? <span className="pets-widget__age">{ageLabel}</span> : null}
              </div>
              <span className="pets-widget__emoji" aria-hidden>
                🐕
              </span>
            </div>
            <div className="pets-widget__stats">
              <button
                type="button"
                className="pets-widget__stat-btn"
                onClick={(e) => {
                  e.preventDefault()
                  e.stopPropagation()
                  setSheet({ open: true, kind: 'feeding' })
                }}
              >
                🍖 {data.stats.feedings_today}/{data.feedings_per_day}
              </button>
              <button
                type="button"
                className="pets-widget__stat-btn"
                onClick={(e) => {
                  e.preventDefault()
                  e.stopPropagation()
                  setSheet({ open: true, kind: 'walk' })
                }}
              >
                🦮 {data.stats.walks_today}/{data.walks_per_day}
              </button>
            </div>
            {data.procedures_today?.length > 0 ? (
              <p className="pets-widget__proc-hint">
                Процедур сегодня: {data.procedures_today.length}
              </p>
            ) : null}
          </div>
        )}
      </Card>

      <PetCareSheet
        open={sheet.open}
        kind={sheet.kind}
        data={{
          feeding_slots: data?.feeding_slots,
          walk_slots: data?.walk_slots,
        }}
        onClose={() => setSheet({ open: false, kind: null })}
      />
    </>
  )
}