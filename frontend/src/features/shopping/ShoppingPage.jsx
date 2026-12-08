import { useState } from 'react'
import { Plus } from 'lucide-react'
import { clearDone, shopping } from './api'
import { Empty, PageHead, Row } from '../../components/ui/Parts'

export default function ShoppingPage() {
  const { data = [], isLoading } = shopping.useList()
  const create = shopping.useCreate()
  const update = shopping.useUpdate()
  const remove = shopping.useRemove()
  const clear = shopping.useAction(clearDone)
  const [title, setTitle] = useState('')
  const [quantity, setQuantity] = useState('')

  const submit = (e) => {
    e.preventDefault()
    if (!title.trim()) return
    create.mutate({ title: title.trim(), quantity: quantity.trim() || null })
    setTitle('')
    setQuantity('')
  }
  const doneCount = data.filter((i) => i.done).length

  return (
    <>
      <PageHead title="Список покупок" hint="Общий список для всей семьи">
        {doneCount > 0 && (
          <button className="btn btn--ghost" onClick={() => clear.mutate()}>
            Убрать купленное ({doneCount})
          </button>
        )}
      </PageHead>

      <form className="form" onSubmit={submit}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Что купить?" aria-label="Название" />
        <input className="w-sm" value={quantity} onChange={(e) => setQuantity(e.target.value)} placeholder="Сколько" aria-label="Количество" />
        <button className="btn"><Plus size={16} /> Добавить</button>
      </form>

      {isLoading ? null : data.length === 0 ? (
        <Empty>Список пуст. Добавьте первую покупку выше.</Empty>
      ) : (
        <ul className="list">
          {data.map((i) => (
            <Row
              key={i.id}
              checked={i.done}
              title={i.title}
              aside={i.quantity}
              onToggle={() => update.mutate({ id: i.id, done: !i.done })}
              onDelete={() => remove.mutate(i.id)}
            />
          ))}
        </ul>
      )}
    </>
  )
}
