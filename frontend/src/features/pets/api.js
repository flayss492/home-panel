import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createResource } from '../../api/createResource'
import { api } from '../../api/client'

export const PET_DISPLAY_NAME = 'Федя'

export const pets = createResource('/api/pets', 'pets')

const homeKey = ['pets', 'home']

export const petHome = {
  useHome: () =>
    useQuery({
      queryKey: homeKey,
      queryFn: () => api.get('/api/pets/home'),
    }),

  useUpdate: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (data) => api.patch('/api/pets/home', data),
      onSuccess: () => qc.invalidateQueries({ queryKey: homeKey }),
    })
  },

  useLog: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (data) => api.post('/api/pets/home/log', data),
      onSuccess: () => qc.invalidateQueries({ queryKey: homeKey }),
    })
  },
}

export const PET_KINDS = {
  dog: '🐕 Собака',
  cat: '🐈 Кошка',
  bird: '🐦 Птица',
  rodent: '🐹 Грызун',
  fish: '🐠 Рыбки',
  other: '🐾 Другое',
}

export const ACTIVITY_CATEGORIES = {
  feeding: '🍖 Кормление',
  walk: '🦮 Прогулка',
  procedure: '💊 Процедура',
  vet: '💉 Ветеринар',
  groom: '✂️ Уход',
  play: '🎾 Игры',
  note: '📝 Заметка',
}

function activitiesKey(petId) {
  return ['pets', 'activities', petId]
}

export const petActivities = {
  useList: (petId) =>
    useQuery({
      queryKey: activitiesKey(petId),
      queryFn: () => api.get(`/api/pets/${petId}/activities`),
      enabled: petId != null,
    }),

  useCreate: (petId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (data) => api.post(`/api/pets/${petId}/activities`, data),
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: activitiesKey(petId) })
      },
    })
  },

  useRemove: (petId) => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: (id) => api.delete(`/api/pets/${petId}/activities/${id}`),
      onSuccess: () => qc.invalidateQueries({ queryKey: activitiesKey(petId) }),
    })
  },
}