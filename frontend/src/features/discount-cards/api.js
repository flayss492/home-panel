import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../api/client'
import { ApiError } from '../../lib/apiError'

const BASE = import.meta.env.VITE_API_URL ?? ''
const cardsKey = ['discount-cards']

function shouldRetryQuery(failureCount, error) {
  if (error instanceof ApiError) {
    if (error.status === 404 || error.status === 401 || error.status === 403) return false
    if (error.status >= 400 && error.status < 500 && error.status !== 429) return false
  }
  return failureCount < 2
}

async function parseErrorMessage(res) {
  const text = await res.text()
  if (!text) return `Ошибка ${res.status}`
  try {
    const json = JSON.parse(text)
    if (typeof json.detail === 'string') return json.detail
  } catch {
    /* plain text */
  }
  return text
}

export function discountCardPhotoUrl(cardId) {
  return `${BASE}/api/discount-cards/${cardId}/photo`
}

export async function uploadDiscountCard({ shopName, file }) {
  const form = new FormData()
  form.append('shop_name', shopName)
  form.append('photo', file)

  const res = await fetch(`${BASE}/api/discount-cards`, {
    method: 'POST',
    credentials: 'include',
    body: form,
  })

  if (!res.ok) {
    const message = await parseErrorMessage(res)
    throw new ApiError(message, { status: res.status, detail: message })
  }
  return res.json()
}

export const discountCards = {
  useList: () =>
    useQuery({
      queryKey: cardsKey,
      queryFn: () => api.get('/api/discount-cards'),
      retry: shouldRetryQuery,
    }),

  useUpload: () => {
    const qc = useQueryClient()
    return useMutation({
      mutationFn: uploadDiscountCard,
      onSuccess: () => qc.invalidateQueries({ queryKey: cardsKey }),
    })
  },
}