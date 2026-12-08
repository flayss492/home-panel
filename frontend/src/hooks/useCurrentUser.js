// Заглушка. Когда появится авторизация — заменить на запрос /api/me или контекст.
export function useCurrentUser() {
  return { name: 'Юзер' }
}
