import { createResource } from '../../api/createResource'
export const expenses = createResource('/api/expenses', 'expenses')

export const CATEGORIES = {
  restaurants: '☕ Кафе и рестораны',
  groceries: '🛒 Продукты',
  transport: '🚗 Транспорт',
  fuel: '⛽ Бензин',
  housing: '🏠 Жильё и коммунальные услуги',
  clothing: '🛍 Покупки и одежда',
  health: '💊 Здоровье и аптека',
  sport: '🏃 Спорт',
  household: '🏡 Бытовые товары для дома',
  gadgets: '🔌 Гаджеты и бытовая техника',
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

export function categoryLabel(code) {
  if (code === 'food') return CATEGORIES.groceries
  return CATEGORIES[code] ?? code
}

function normalizeCategory(code) {
  return code === 'food' ? 'groceries' : code
}

export function summarize(items) {
  const total = items.reduce((s, e) => s + Number(e.amount), 0)
  const byCat = {}
  items.forEach((e) => {
    const cat = normalizeCategory(e.category)
    byCat[cat] = (byCat[cat] || 0) + Number(e.amount)
  })
  const cats = Object.entries(byCat).sort((a, b) => b[1] - a[1])
  return { total, cats }
}

export function expensesInCategory(items, category) {
  return items.filter((e) => normalizeCategory(e.category) === category)
}

export function expensesOnDay(items, day) {
  return items
    .filter((e) => e.spent_at === day)
    .sort((a, b) => Number(b.amount) - Number(a.amount))
}

/** Дни по возрастанию: { day, total, byUser: { chatId: sum } } */
export function dailySpendByUser(items) {
  const byDay = {}
  for (const e of items) {
    const day = e.spent_at
    if (!byDay[day]) byDay[day] = { total: 0, byUser: {} }
    const amount = Number(e.amount)
    byDay[day].total += amount
    const uid = e.owner_chat_id || 'unknown'
    byDay[day].byUser[uid] = (byDay[day].byUser[uid] || 0) + amount
  }
  return Object.entries(byDay)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([day, data]) => ({ day, ...data }))
}

export function sumByUser(items) {
  const out = {}
  for (const e of items) {
    const uid = e.owner_chat_id || 'unknown'
    out[uid] = (out[uid] || 0) + Number(e.amount)
  }
  return out
}