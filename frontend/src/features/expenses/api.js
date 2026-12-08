import { createResource } from '../../api/createResource'
export const expenses = createResource('/api/expenses', 'expenses')

// Категории — единое место правды для формы и графиков
export const CATEGORIES = {
  food: 'Продукты',
  home: 'Дом',
  transport: 'Транспорт',
  fun: 'Развлечения',
  health: 'Здоровье',
  other: 'Другое',
}

export function summarize(items) {
  const total = items.reduce((s, e) => s + Number(e.amount), 0)
  const byCat = {}
  items.forEach((e) => (byCat[e.category] = (byCat[e.category] || 0) + Number(e.amount)))
  const cats = Object.entries(byCat).sort((a, b) => b[1] - a[1])
  return { total, cats }
}
