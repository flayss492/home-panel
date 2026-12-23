import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading, Row } from '../../components/ui/Parts'
import { dayLabel, timeLabel } from '../../lib/format'
import { events } from './api'
import { repeatLabel } from './eventRepeat'

export default function EventsWidget() {
  const { data = [], isLoading, isError, error, refetch } = events.useList({ upcoming: true })

  return (
    <Card title="События" to="/events" accent="var(--c-event)" layout="mid">
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>Ближайших событий нет.</Empty>
      ) : (
        <ul className="list list--compact">
          {data.slice(0, 5).map((ev) => {
            const repeat = repeatLabel(ev)
            return (
              <Row
                key={`${ev.id}-${ev.starts_at}`}
                title={ev.title}
                meta={`${dayLabel(ev.starts_at)}${ev.location ? ' · ' + ev.location : ''}${repeat ? ' · ' + repeat : ''}`}
                aside={timeLabel(ev.starts_at)}
              />
            )
          })}
        </ul>
      )}
    </Card>
  )
}
