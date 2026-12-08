import Card from '../../components/ui/Card'
import { Empty, LoadError, Loading, Row } from '../../components/ui/Parts'
import { shopping } from './api'

export default function ShoppingWidget() {
  const { data = [], isLoading, isError, error, refetch } = shopping.useOpenItems()
  const update = shopping.useUpdateAnyItem()

  const open = data.slice(0, 6)

  return (
    <Card
      title="Список покупок"
      to="/shopping"
      accent="var(--c-shop)"
      layout="narrow"
      footer={data.length > 6 ? `и ещё ${data.length - 6}` : null}
    >
      {isLoading ? (
        <Loading />
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : open.length === 0 ? (
        <Empty>Всё куплено.</Empty>
      ) : (
        <ul className="list list--compact">
          {open.map((i) => (
            <Row
              key={`${i.list_id}-${i.id}`}
              title={i.title}
              aside={i.quantity}
              meta={i.list_display_name}
              checked={false}
              busy={update.isPending}
              onToggle={() => update.mutate({ listId: i.list_id, id: i.id, done: true })}
            />
          ))}
        </ul>
      )}
    </Card>
  )
}