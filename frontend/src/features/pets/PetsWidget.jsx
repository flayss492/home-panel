import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading } from '../../components/ui/Parts'
import { PET_DISPLAY_NAME, petHome } from './api'

export default function PetsWidget() {
  const { data, isLoading, isError, error, refetch } = petHome.useHome()

  return (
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
            <span className="pets-widget__name">{PET_DISPLAY_NAME}</span>
            <span className="pets-widget__emoji" aria-hidden>
              🐕
            </span>
          </div>
          <div className="pets-widget__stats">
            <span>
              🍖 {data.stats.feedings_today}/{data.feedings_per_day}
            </span>
            <span>
              🦮 {data.stats.walks_today}/{data.walks_per_day}
            </span>
          </div>
        </div>
      )}
    </Card>
  )
}