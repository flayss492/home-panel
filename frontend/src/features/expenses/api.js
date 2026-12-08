import { createResource } from '../../api/createResource'
export const expenses = createResource('/api/expenses', 'expenses')

export const CATEGORIES = {
  food: '🍔 Еда',
  restaurants: '☕ Кафе и рестораны',
  groceries: '🛒 Продукты',
  transport: '🚗 Транспорт',
  fuel: '⛽ Бензин',
  housing: '🏠 Жильё и коммунальные услуги',
  clothing: '🛍 Покупки и одежда',
  health: '💊 Здоровье и аптека',
  entertainment: '🎮 Развлечения',
  gifts: '🎁 Подарки',
  travel: '✈️ Путешествия',
  communication: '📱 Связь и интернет',
  education: '📚 Образование',
  pets: '🐶 Домашние животные',
  subscriptions: '💳 Подписки',
  finance: '💰 Переводы и финансы',
  other: '📦 Другое',
}

export function summarize(items) {
  const total = items.reduce((s, e) => s + Number(e.amount), 0)
  const byCat = {}
  items.forEach((e) => (byCat[e.category] = (byCat[e.category] || 0) + Number(e.amount)))
  const cats = Object.entries(byCat).sort((a, b) => b[1] - a[1])
  return { total, cats }
}