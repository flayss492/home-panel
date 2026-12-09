import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import { ApiError } from '../../lib/apiError'

function shouldRetryQuery(failureCount, error) {
  if (error instanceof ApiError) {
    if (error.status === 404 || error.status === 401 || error.status === 403) return false
    if (error.status >= 400 && error.status < 500 && error.status !== 429) return false
  }
  return failureCount < 2
}

export function useUtilityBills() {
  return useQuery({
    queryKey: ['utilities'],
    queryFn: () => api.get('/api/utilities'),
    retry: shouldRetryQuery,
    refetchInterval: 30_000,
  })
}

export const MONTHS = [
  'январь',
  'февраль',
  'март',
  'апрель',
  'май',
  'июнь',
  'июль',
  'август',
  'сентябрь',
  'октябрь',
  'ноябрь',
  'декабрь',
]

export function periodLabel(bill) {
  const name = MONTHS[(bill.month || 1) - 1] ?? bill.sheet_name
  return `${name} ${bill.year}`
}

export function periodShort(bill) {
  const month = String(bill.month).padStart(2, '0')
  const year = String(bill.year).slice(-2)
  return `${month}.${year}`
}
