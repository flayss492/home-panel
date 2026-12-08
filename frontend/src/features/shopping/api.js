import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../../lib/apiError'
import { api } from '../../api/client'
const listsKey = ['shopping', 'lists']
const openKey = ['shopping', 'open']

function shouldRetryQuery(failureCount, error) {
  if (error instanceof ApiError) {
    if (error.status === 404 || error.status === 401 || error.status === 403) return false
    if (error.status >= 400 && error.status < 500 && error.status !== 429) return false
  }
  return failureCount < 2
}

function itemsKey(listId) {
  return ['shopping', 'items', listId]
}

function listDetailKey(listId) {
  return ['shopping', 'list', listId]
}

function invalidateList(qc, listId) {
  qc.invalidateQueries({ queryKey: listsKey })
  qc.invalidateQueries({ queryKey: openKey })
  if (listId != null) {
    qc.invalidateQueries({ queryKey: itemsKey(listId) })
    qc.invalidateQueries({ queryKey: listDetailKey(listId) })
  }
}

export const shopping = {
  useLists: () =>
    useQuery({
      queryKey: listsKey,
      queryFn: () => api.get('/api/shopping/lists'),
      retry: shouldRetryQuery,
    }),

  useListDetail: (listId) =>
    useQuery({
      queryKey: listDetailKey(listId),
      queryFn: () => api.get(`/api/shopping/lists/${listId}`),
      enabled: listId != null,
      retry: shouldRetryQuery,
    }),

  useItems: (listId) =>
    useQuery({
      queryKey: itemsKey(listId),
      queryFn: () => api.get(`/api/shopping/lists/${listId}/items`),
      enabled: listId != null,
      retry: shouldRetryQuery,
    }),

  useOpenItems: () =>
    useQuery({
      queryKey: openKey,
      queryFn: () => api.get('/api/shopping/open'),
      retry: shouldRetryQuery,
    }),

  useCreateList: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (data) => api.post('/api/shopping/lists', data),
      onSuccess: () => invalidateList(qc),
    })
  },

  useDeleteList: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (listId) => api.delete(`/api/shopping/lists/${listId}`),
      onSuccess: (_, listId) => invalidateList(qc, listId),
    })
  },

  useShareList: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: ({ listId, chat_id }) => api.post(`/api/shopping/lists/${listId}/share`, { chat_id }),
      onSuccess: (_, { listId }) => invalidateList(qc, listId),
    })
  },

  useUnshareList: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: ({ listId, chat_id }) => api.delete(`/api/shopping/lists/${listId}/share/${chat_id}`),
      onSuccess: (_, { listId }) => invalidateList(qc, listId),
    })
  },

  useCreateItem: (listId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (data) => api.post(`/api/shopping/lists/${listId}/items`, data),
      onSuccess: () => invalidateList(qc, listId),
    })
  },

  useUpdateItem: (listId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: ({ id, ...data }) => api.patch(`/api/shopping/lists/${listId}/items/${id}`, data),
      onSuccess: () => invalidateList(qc, listId),
    })
  },

  useRemoveItem: (listId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (id) => api.delete(`/api/shopping/lists/${listId}/items/${id}`),
      onSuccess: () => invalidateList(qc, listId),
    })
  },

  useUpdateAnyItem: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: ({ listId, id, ...data }) =>
        api.patch(`/api/shopping/lists/${listId}/items/${id}`, data),
      onSuccess: (_, { listId }) => invalidateList(qc, listId),
    })
  },

  useClearDone: (listId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: () => api.delete(`/api/shopping/lists/${listId}/items/done/clear`),
      onSuccess: () => invalidateList(qc, listId),
    })
  },
}

export { shoppingInboxWsUrl, shoppingListWsUrl } from './shoppingWs'