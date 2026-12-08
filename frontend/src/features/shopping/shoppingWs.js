function wsBase() {
  const base = import.meta.env.VITE_API_URL ?? ''
  if (base) {
    const url = new URL(base)
    const proto = url.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${proto}//${url.host}`
  }
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${window.location.host}`
}

export function shoppingListWsUrl(listId) {
  return `${wsBase()}/api/shopping/ws/lists/${listId}`
}

export function shoppingInboxWsUrl() {
  return `${wsBase()}/api/shopping/ws/inbox`
}

export function applyShoppingWsMessage(qc, raw) {
  let msg
  try {
    msg = JSON.parse(raw)
  } catch {
    return
  }
  if (msg.type === 'lists_changed') {
    qc.invalidateQueries({ queryKey: ['shopping', 'lists'] })
    qc.invalidateQueries({ queryKey: ['shopping', 'open'] })
    return
  }
  if (msg.type === 'list_updated' && msg.list_id != null) {
    const listId = msg.list_id
    qc.invalidateQueries({ queryKey: ['shopping', 'items', listId] })
    qc.invalidateQueries({ queryKey: ['shopping', 'list', listId] })
    qc.invalidateQueries({ queryKey: ['shopping', 'lists'] })
    qc.invalidateQueries({ queryKey: ['shopping', 'open'] })
  }
}