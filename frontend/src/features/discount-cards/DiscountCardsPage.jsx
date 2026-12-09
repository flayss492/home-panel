import { useEffect, useMemo, useState } from 'react'
import { ChevronRight, ImagePlus } from 'lucide-react'
import { Empty, FormFeedback, LoadError, Loading, PageHead } from '../../components/ui/Parts'
import { discountCards } from './api'
import DiscountCardViewer from './DiscountCardViewer'

export default function DiscountCardsPage() {
  const listQ = discountCards.useList()
  const upload = discountCards.useUpload()
  const [shopName, setShopName] = useState('')
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [formError, setFormError] = useState(null)
  const [fileInputKey, setFileInputKey] = useState(0)
  const [openCard, setOpenCard] = useState(null)

  const sorted = useMemo(() => {
    const rows = listQ.data ?? []
    return [...rows].sort((a, b) => a.shop_name.localeCompare(b.shop_name, 'ru'))
  }, [listQ.data])

  useEffect(() => {
    if (!openCard) return undefined
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setOpenCard(null)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [openCard])

  const onPickFile = (event) => {
    const picked = event.target.files?.[0] ?? null
    setFile(picked)
    setFormError(null)
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl(picked ? URL.createObjectURL(picked) : null)
  }

  const onSubmit = (event) => {
    event.preventDefault()
    const name = shopName.trim()
    if (!name || !file) {
      setFormError(new Error('Укажите магазин и выберите фото карты'))
      return
    }
    if (name.length > 60) {
      setFormError(new Error('Название магазина — не длиннее 60 символов'))
      return
    }
    setFormError(null)
    upload.mutate(
      { shopName: name, file },
      {
        onSuccess: (saved) => {
          setShopName('')
          setFile(null)
          if (previewUrl) URL.revokeObjectURL(previewUrl)
          setPreviewUrl(null)
          setFileInputKey((v) => v + 1)
          if (openCard && saved?.shop_name?.toLowerCase() === openCard.shop_name.toLowerCase()) {
            setOpenCard(saved)
          }
        },
        onError: (error) => setFormError(error),
      },
    )
  }

  if (listQ.isLoading) return <Loading />
  if (listQ.isError) return <LoadError error={listQ.error} onRetry={() => listQ.refetch()} />

  return (
    <div className="dc-page">
      <PageHead
        title="Скидочные карты"
        hint="Карты лояльности хранятся на сервере хаба — в боте и в приложении один список"
      />

      <form className="dc-add" onSubmit={onSubmit}>
        <h2 className="dc-add__title">
          <ImagePlus size={18} aria-hidden /> Добавить или обновить карту
        </h2>
        <p className="dc-add__hint">
          Для одного магазина сохраняется одна карта — повторная загрузка заменит фото.
        </p>
        <div className="dc-add__fields">
          <input
            type="text"
            value={shopName}
            onChange={(e) => setShopName(e.target.value)}
            placeholder="Название магазина"
            maxLength={60}
            aria-label="Название магазина"
          />
          <label className="dc-add__file">
            <span>Фото карты</span>
            <input
              key={fileInputKey}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={onPickFile}
            />
          </label>
          <button type="submit" className="btn" disabled={upload.isPending}>
            {upload.isPending ? 'Загрузка…' : 'Сохранить'}
          </button>
        </div>
        {previewUrl && (
          <img className="dc-add__preview" src={previewUrl} alt="Предпросмотр карты" />
        )}
        <FormFeedback error={formError} />
      </form>

      {sorted.length === 0 ? (
        <Empty>Карт пока нет — добавьте через форму выше или командой /add_discount_card в боте.</Empty>
      ) : (
        <ul className="dc-list">
          {sorted.map((card) => (
            <li key={card.id}>
              <button
                type="button"
                className="dc-list__item"
                onClick={() => setOpenCard(card)}
              >
                <span className="dc-list__name">{card.shop_name}</span>
                <ChevronRight size={18} className="dc-list__chev" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}

      <DiscountCardViewer card={openCard} onClose={() => setOpenCard(null)} />
    </div>
  )
}