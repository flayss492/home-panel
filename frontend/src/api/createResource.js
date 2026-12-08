import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

/**
 * Фабрика хуков для REST-ресурса. Новая фича = одна строка:
 *   export const pets = createResource('/api/pets', 'pets')
 */
export function createResource(path, key) {
  const useList = (params = {}) =>
    useQuery({ queryKey: [key, params], queryFn: () => api.get(path, params) })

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
