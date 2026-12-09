export class ApiError extends Error {
  constructor(message, { status, detail } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** Понятное сообщение для пользователя (русский UI). */
export function userMessageForError(err) {
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return 'Нет подключения к интернету. Проверьте сеть и попробуйте снова.'
  }
  if (err instanceof ApiError) {
    if (err.status === 401) return 'Нужно войти в систему.'
    if (err.status === 403) return 'Недостаточно прав для этого действия.'
    if (err.status === 404) return 'Запись не найдена. Обновите страницу.'
    if (err.status === 422) return err.message || 'Проверьте введённые данные.'
    if (err.status === 429) return err.message || 'Слишком много запросов. Подождите немного.'
    if (err.status === 502 || err.status === 503) {
      return err.message || 'Сервер временно недоступен. Попробуйте позже.'
    }
    if (err.status >= 500) return 'Сервер временно недоступен. Попробуйте позже.'
    return err.message || 'Не удалось выполнить запрос.'
  }
  if (err?.name === 'AbortError') return 'Превышено время ожидания ответа сервера.'
  if (err?.name === 'TypeError') {
    return 'Не удалось связаться с сервером. Запущен ли бэкенд?'
  }
  if (err instanceof Error && err.message) return err.message
  return 'Что-то пошло не так. Попробуйте ещё раз.'
}