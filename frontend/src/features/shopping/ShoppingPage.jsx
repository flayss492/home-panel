import { useEffect, useMemo, useState } from 'react'
import { ListPlus, Plus, Share2, Trash2, UserMinus } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { Empty, FormFeedback, LoadError, Loading, PageHead, Row } from '../../components/ui/Parts'
import { LIMITS } from '../../lib/limits'
import { shopping } from './api'
import { useShoppingListSync } from './useShoppingListSync'

function SharePanel({ listId, detail, users, currentChatId }) {
  const share = shopping.useShareList()
  const unshare = shopping.useUnshareList()
  const [open, setOpen] = useState(false)
  const [pick, setPick] = useState('')
  const [err, setErr] = useState(null)

  const isOwner = detail?.owner_chat_id === currentChatId
  const shared = detail?.shared_with ?? []

  const candidates = useMemo(
    () => users.filter((u) => u.chat_id !== currentChatId && !shared.includes(u.chat_id)),
    [users, currentChatId, shared],
  )

  const nameById = useMemo(() => Object.fromEntries(users.map((u) => [u.chat_id, u.name])), [users])

  if (!isOwner) return null

  const submitShare = (e) => {
    e.preventDefault()
    if (!pick) return
    setErr(null)
    share.mutate(
      { listId, chat_id: pick },
      { onSuccess: () => setPick(''), onError: (error) => setErr(error) },
    )
  }

  return (
    <div className="shop-share">
      <button type="button" className="btn btn--ghost btn--sm" onClick={() => setOpen((v) => !v)}>
        <Share2 size={15} /> Доступ
      </button>
      {open && (
        <div className="shop-share__panel">
          <p className="shop-share__hint">
            По умолчанию список видите только вы. Откройте доступ семье — изменения синхронизируются сразу.
          </p>
          <form className="shop-share__form" onSubmit={submitShare}>
            <select value={pick} onChange={(e) => setPick(e.target.value)} aria-label="Кому открыть доступ">
              <option value="">Кому открыть…</option>
              {candidates.map((u) => (
                <option key={u.chat_id} value={u.chat_id}>
                  {u.name}
                </option>
              ))}
            </select>
            <button type="submit" className="btn btn--sm" disabled={!pick || share.isPending}>
              Открыть
            </button>
          </form>
          <FormFeedback error={err} />
          {shared.length > 0 && (
            <ul className="shop-share__chips">
              {shared.map((id) => (
                <li key={id}>
                  <span>{nameById[id] ?? id}</span>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label={`Закрыть доступ для ${nameById[id] ?? id}`}
                    disabled={unshare.isPending}
                    onClick={() => unshare.mutate({ listId, chat_id: id })}
                  >
                    <UserMinus size={14} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}

export default function ShoppingPage() {
  const { user, users, ready } = useCurrentUser()
  const [searchParams, setSearchParams] = useSearchParams()
  const listsQ = shopping.useLists()
  const createList = shopping.useCreateList()
  const deleteList = shopping.useDeleteList()

  const lists = listsQ.data ?? []
  const paramId = searchParams.get('list')
  const selectedId = paramId ? Number(paramId) : lists[0]?.id ?? null

  useEffect(() => {
    if (!lists.length) return
    const valid = lists.some((l) => l.id === selectedId)
    if (!valid) setSearchParams({ list: String(lists[0].id) }, { replace: true })
  }, [lists, selectedId, setSearchParams])

  const detailQ = shopping.useListDetail(selectedId)
  const itemsQ = shopping.useItems(selectedId)
  const createItem = shopping.useCreateItem(selectedId)
  const updateItem = shopping.useUpdateItem(selectedId)
  const removeItem = shopping.useRemoveItem(selectedId)
  const clearDone = shopping.useClearDone(selectedId)

  useShoppingListSync(selectedId)

  const [newListName, setNewListName] = useState('')
  const [title, setTitle] = useState('')
  const [quantity, setQuantity] = useState('')
  const [formError, setFormError] = useState(null)
  const [listError, setListError] = useState(null)

  const items = itemsQ.data ?? []
  const doneCount = items.filter((i) => i.done).length
  const listBusy = updateItem.isPending || removeItem.isPending
  const activeList = lists.find((l) => l.id === selectedId)
  const displayTitle = detailQ.data?.display_name ?? activeList?.display_name ?? 'Список покупок'

  const selectList = (id) => setSearchParams({ list: String(id) })

  const submitList = (e) => {
    e.preventDefault()
    setListError(null)
    createList.mutate(
      { name: newListName.trim() || null },
      {
        onSuccess: (created) => {
          setNewListName('')
          selectList(created.id)
        },
        onError: (err) => setListError(err),
      },
    )
  }

  const submitItem = (e) => {
    e.preventDefault()
    const trimmed = title.trim()
    if (!trimmed || selectedId == null) return
    setFormError(null)
    createItem.mutate(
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

  if (!ready) {
    return <Loading>Загружаем профиль…</Loading>
  }

  return (
    <>
      <PageHead title="Списки покупок" hint={`Вы вошли как ${user?.name ?? 'гость'}`} />

      <div className="shop-layout">
        <aside className="shop-lists" aria-label="Ваши списки">
          <form className="shop-lists__new" onSubmit={submitList}>
            <input
              value={newListName}
              onChange={(e) => setNewListName(e.target.value)}
              placeholder="Название (необязательно)"
              aria-label="Название нового списка"
              maxLength={LIMITS.title}
            />
            <button type="submit" className="btn btn--sm" disabled={createList.isPending}>
              <ListPlus size={16} /> {createList.isPending ? '…' : 'Новый'}
            </button>
          </form>
          <FormFeedback error={listError} />

          {listsQ.isLoading ? (
            <Loading />
          ) : listsQ.isError ? (
            <LoadError error={listsQ.error} onRetry={() => listsQ.refetch()} />
          ) : lists.length === 0 ? (
            <Empty>Создайте первый список — внутри будут позиции для магазина.</Empty>
          ) : (
            <ul className="shop-lists__items">
              {lists.map((l) => (
                <li key={l.id}>
                  <button
                    type="button"
                    className={`shop-lists__item${l.id === selectedId ? ' shop-lists__item--active' : ''}`}
                    onClick={() => selectList(l.id)}
                  >
                    <span className="shop-lists__name">{l.display_name}</span>
                    <span className="shop-lists__meta">{l.open_count > 0 ? `${l.open_count} открыто` : 'пусто'}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>

        <section className="shop-detail" aria-labelledby="shop-detail-title">
          {selectedId == null ? (
            <Empty>Выберите или создайте список слева.</Empty>
          ) : (
            <>
              <div className="shop-detail__head">
                <h2 id="shop-detail-title" className="shop-detail__title">
                  {displayTitle}
                </h2>
                <div className="shop-detail__actions">
                  <SharePanel
                    listId={selectedId}
                    detail={detailQ.data}
                    users={users}
                    currentChatId={user?.chat_id}
                  />
                  {detailQ.data?.owner_chat_id === user?.chat_id && (
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      disabled={deleteList.isPending}
                      onClick={() => {
                        if (!window.confirm('Удалить этот список?')) return
                        deleteList.mutate(selectedId, {
                          onSuccess: () => setSearchParams({}, { replace: true }),
                        })
                      }}
                    >
                      <Trash2 size={15} /> Удалить
                    </button>
                  )}
                  {doneCount > 0 && (
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      disabled={clearDone.isPending}
                      onClick={() => clearDone.mutate()}
                    >
                      {clearDone.isPending ? '…' : `Убрать купленное (${doneCount})`}
                    </button>
                  )}
                </div>
              </div>

              <form className="shop-add" onSubmit={submitItem} noValidate>
                <Plus className="shop-add__icon" size={20} aria-hidden />
                <input
                  className="shop-add__title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Что купить?"
                  aria-label="Название"
                  maxLength={LIMITS.title}
                />
                <input
                  className="shop-add__qty"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  placeholder="Кол-во"
                  aria-label="Количество"
                  maxLength={LIMITS.quantity}
                />
                <button className="btn shop-add__btn" type="submit" disabled={createItem.isPending || !title.trim()}>
                  <Plus size={16} />
                  <span>{createItem.isPending ? 'Добавляем…' : 'Добавить'}</span>
                </button>
              </form>
              <FormFeedback error={formError} />

              {itemsQ.isLoading ? (
                <Loading>Загружаем позиции…</Loading>
              ) : itemsQ.isError ? (
                <LoadError error={itemsQ.error} onRetry={() => itemsQ.refetch()} />
              ) : items.length === 0 ? (
                <Empty>Пока пусто — добавьте первую покупку.</Empty>
              ) : (
                <ul className="list">
                  {items.map((i) => (
                    <Row
                      key={i.id}
                      checked={i.done}
                      title={i.title}
                      aside={i.quantity}
                      busy={listBusy}
                      onToggle={() => updateItem.mutate({ id: i.id, done: !i.done })}
                      onDelete={() => removeItem.mutate(i.id)}
                    />
                  ))}
                </ul>
              )}
            </>
          )}
        </section>
      </div>
    </>
  )
}