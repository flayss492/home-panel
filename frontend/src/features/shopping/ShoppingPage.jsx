import { useState } from 'react'
import { Plus } from 'lucide-react'
import { clearDone, shopping } from './api'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'

export default function ShoppingPage() {
  const { data = [], isLoading, isError, error, refetch } = shopping.useList()
  const create = shopping.useCreate()
  const update = shopping.useUpdate()
  const remove = shopping.useRemove()
  const clear = shopping.useAction(clearDone)
  const [title, setTitle] = useState('')
  const [quantity, setQuantity] = useState('')
  const [formError, setFormError] = useState(null)
  const listBusy = update.isPending || remove.isPending

  const submit = (e) => {
    e.preventDefault()
    const trimmed = title.trim()
    if (!trimmed) return
    setFormError(null)
    create.mutate(
      { title: trimmed, quantity: quantity.trim() || null },
      {
        onSuccess: () => {
          setTitle('')
          setQuantity('')
        },
        onError: (err) => setFormError(err),
      },
    )
  }
  const doneCount = data.filter((i) => i.done).length

  return (
    <>
      <PageHead title="Список покупок" hint="Общий список для всей семьи">
        {doneCount > 0 && (
          <button
            type="button"
            className="btn btn--ghost"
            disabled={clear.isPending}
            onClick={() => clear.mutate()}
          >
            {clear.isPending ? 'Убираем…' : `Убрать купленное (${doneCount})`}
          </button>
        )}
      </PageHead>

      <form className="form" onSubmit={submit} noValidate>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Что купить?"
          aria-label="Название"
          maxLength={LIMITS.title}
          required
        />
        <input
          className="w-sm"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          placeholder="Сколько"
          aria-label="Количество"
          maxLength={LIMITS.quantity}
        />
        <button className="btn" type="submit" disabled={create.isPending || !title.trim()}>
          <Plus size={16} /> {create.isPending ? 'Добавляем…' : 'Добавить'}
        </button>
      </form>
      <FormFeedback error={formError} />

      {isLoading ? (
        <Loading>Загружаем список…</Loading>
      ) : isError ? (
        <LoadError error={error} onRetry={() => refetch()} />
      ) : data.length === 0 ? (
        <Empty>Список пуст. Добавьте первую покупку выше.</Empty>
      ) : (
        <ul className="list">
          {data.map((i) => (
            <Row
              key={i.id}
              checked={i.done}
              title={i.title}
              aside={i.quantity}
              busy={listBusy}
              onToggle={() => update.mutate({ id: i.id, done: !i.done })}
              onDelete={() => remove.mutate(i.id)}
            />
          ))}
        </ul>
      )}
    </>
  )
}