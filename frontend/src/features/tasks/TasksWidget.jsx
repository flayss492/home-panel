import { CheckSquare } from 'lucide-react'
import Card from '../../components/ui/Card'
import { Empty, Row } from '../../components/ui/Parts'
import { tasks } from './api'

export default function TasksWidget() {
  const { data = [] } = tasks.useList({ scope: 'today' })
  const update = tasks.useUpdate()
  const left = data.filter((t) => !t.done).length

  return (
    <Card title="Дела на сегодня" icon={CheckSquare} to="/tasks" accent="var(--c-task)"
      footer={data.length ? `Осталось ${left} из ${data.length}` : null}>
      {data.length === 0 ? (
        <Empty>На сегодня ничего не запланировано.</Empty>
      ) : (
        <ul className="list list--compact">
          {data.slice(0, 6).map((t) => (
            <Row key={t.id} checked={t.done} title={t.title}
              onToggle={() => update.mutate({ id: t.id, done: !t.done })} />
          ))}
        </ul>
      )}
    </Card>
  )
}
