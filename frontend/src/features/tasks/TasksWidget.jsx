import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading, Row } from '../../components/ui/Parts'
import { tasks } from './api'

export default function TasksWidget() {
  const { data = [], isLoading, isError, error, refetch } = tasks.useList({ scope: 'today' })
  const update = tasks.useUpdate()
  const left = data.filter((t) => !t.done).length

  return (
    <Card title="Дела на сегодня" to="/tasks" accent="var(--c-task)" layout="mid"
      footer={data.length ? `Осталось ${left} из ${data.length}` : null}>
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>На сегодня ничего не запланировано.</Empty>
      ) : (
        <ul className="list list--compact">
          {data.slice(0, 6).map((t) => (
            <Row key={t.id} checked={t.done} title={t.title}
              busy={update.isPending}
              onToggle={() => update.mutate({ id: t.id, done: !t.done })} />
          ))}
        </ul>
      )}
    </Card>
  )
}
