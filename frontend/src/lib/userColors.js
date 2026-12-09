const PALETTE = ['#5b9fd4', '#6bc9a8', '#c49bde', '#e8a87c', '#f07178', '#56b6c2', '#d4a855']

export function userColor(chatId, users = []) {
  const i = users.findIndex((u) => u.chat_id === chatId)
  if (i >= 0) return PALETTE[i % PALETTE.length]
  return 'var(--text-secondary)'
}