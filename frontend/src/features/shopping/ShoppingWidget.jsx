import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading, Row } from '../../components/ui/Parts'
import { shopping } from './api'

export default function ShoppingWidget() {
  const { data = [], isLoading, isError, error, refetch } = shopping.useList()
  const update = shopping.useUpdate()
  const open = data.filter((i) => !i.done)

  return (
    <Card title="Список покупок" to="/shopping" accent="var(--c-shop)" layout="narrow"
      footer={open.length > 6 ? `и ещё ${open.length - 6}` : null}>
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : open.length === 0 ? (
        <Empty>Всё куплено.</Empty>
      ) : (
        <ul className="list list--compact">
          {open.slice(0, 6).map((i) => (
            <Row key={i.id} title={i.title} aside={i.quantity} checked={false}
              busy={update.isPending}
              onToggle={() => update.mutate({ id: i.id, done: true })} />
          ))}
        </ul>
      )}
    </Card>
  )
}
