import { X } from 'lucide-react'
import { discountCardPhotoUrl } from './api'

export default function DiscountCardViewer({ card, onClose }) {
  if (!card) return null

  return (
    <div className="dc-viewer" role="presentation" onClick={onClose}>
      <div
        className="dc-viewer__panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="dc-viewer-title"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="dc-viewer__head">
          <h2 id="dc-viewer-title">{card.shop_name}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Закрыть">
            <X size={20} />
          </button>
        </header>

        <div className="dc-viewer__frame">
          <img
            src={discountCardPhotoUrl(card.id)}
            alt={`Скидочная карта ${card.shop_name}`}
          />
        </div>

        <footer className="dc-viewer__foot">
          <button type="button" className="btn dc-viewer__close-btn" onClick={onClose}>
            Закрыть
          </button>
        </footer>
      </div>
    </div>
  )
}