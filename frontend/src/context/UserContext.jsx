import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import { isTelegramMiniApp, isTelegramAuthRequired, telegramAuthReady } from '../auth/telegramAuth'

const UserContext = createContext(null)

export function UserProvider({ children }) {
  const queryClient = useQueryClient()
  const [authState, setAuthState] = useState({ status: 'pending', reason: null, message: null })

  useEffect(() => {
    let cancelled = false
    telegramAuthReady.then((result) => {
      if (cancelled) return
      if (result.ok) {
        setAuthState({ status: 'authed', reason: null, message: null })
        return
      }
      setAuthState({
        status: 'denied',
        reason: result.reason,
        message: result.message ?? null,
      })
    })
    return () => {
      cancelled = true
    }
  }, [])

  const authed = authState.status === 'authed'

  const meQ = useQuery({
    queryKey: ['auth', 'me'],
    queryFn: () => api.get('/api/auth/me'),
    enabled: authed,
    staleTime: 60_000,
    retry: false,
  })

  const usersQ = useQuery({
    queryKey: ['users'],
    queryFn: () => api.get('/api/users'),
    enabled: authed && Boolean(meQ.data),
    staleTime: 60_000,
  })

  const user = meQ.data ?? null

  const value = useMemo(
    () => ({
      user,
      chatId: user?.chat_id ?? null,
      users: usersQ.data ?? [],
      usersLoading: usersQ.isLoading,
      usersError: usersQ.isError,
      authStatus: authState.status,
      authReason: authState.reason,
      authMessage: authState.message,
      telegramRequired: isTelegramAuthRequired(),
      isTelegramMiniApp: isTelegramMiniApp(),
      ready: authed && Boolean(user) && !meQ.isLoading,
      signOut: async () => {
        await api.post('/api/auth/logout', {})
        queryClient.clear()
        window.location.reload()
      },
    }),
    [
      user,
      usersQ.data,
      usersQ.isLoading,
      usersQ.isError,
      authState,
      meQ.isLoading,
      queryClient,
    ],
  )

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>
}

export function useCurrentUser() {
  const ctx = useContext(UserContext)
  if (!ctx) throw new Error('useCurrentUser вне UserProvider')
  return ctx
}