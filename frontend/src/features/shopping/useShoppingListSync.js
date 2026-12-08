import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { applyShoppingWsMessage, shoppingListWsUrl } from './shoppingWs'

export function useShoppingListSync(listId) {
  const qc = useQueryClient()

  useEffect(() => {
    if (listId == null) return undefined

    let ws
    let closed = false
    let retryTimer

    const connect = () => {
      if (closed) return
      ws = new WebSocket(shoppingListWsUrl(listId))
      ws.onmessage = (ev) => applyShoppingWsMessage(qc, ev.data)
      ws.onclose = () => {
        if (!closed) retryTimer = window.setTimeout(connect, 2000)
      }
    }

    connect()

    return () => {
      closed = true
      clearTimeout(retryTimer)
      ws?.close()
    }
  }, [listId, qc])
}