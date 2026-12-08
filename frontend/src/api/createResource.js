import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../lib/apiError'
import { api } from './client'

function shouldRetryQuery(failureCount, error) {
  if (error instanceof ApiError) {
    if (error.status === 404 || error.status === 401 || error.status === 403) return false
    if (error.status >= 400 && error.status < 500 && error.status !== 429) return false
  }
  return failureCount < 2
}

/**
 * Фабрика хуков для REST-ресурса. Новая фича = одна строка:
 *   export const pets = createResource('/api/pets', 'pets')
 */
export function createResource(path, key) {
  const useList = (params = {}) =>
    useQuery({
      queryKey: [key, params],
      queryFn: () => api.get(path, params),
      retry: shouldRetryQuery,
    })

  const useMut = (fn) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: fn,
      onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
    })
  }

  return {
    useList,
    useCreate: () => useMut((data) => api.post(path, data)),
    useUpdate: () => useMut(({ id, ...data }) => api.patch(`${path}/${id}`, data)),
    useRemove: () => useMut((id) => api.delete(`${path}/${id}`)),
    useAction: (fn) => useMut(fn),
  }
}