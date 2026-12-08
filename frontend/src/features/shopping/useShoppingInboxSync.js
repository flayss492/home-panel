import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { applyShoppingWsMessage, shoppingInboxWsUrl } from './shoppingWs'

export function useShoppingInboxSync() {
  const qc = useQueryClient()
  const { ready } = useCurrentUser()

  useEffect(() => {
    if (!ready) return undefined

    let ws
    let closed = false
    let retryTimer

    const connect = () => {
      if (closed) return
      ws = new WebSocket(shoppingInboxWsUrl())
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
  }, [ready, qc])
}