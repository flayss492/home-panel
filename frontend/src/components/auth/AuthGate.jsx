import { useCurrentUser } from '../../hooks/useCurrentUser'

function AccessDenied({ title, body }) {
  return (
    <div className="auth-gate">
      <div className="auth-gate__card">
        <h1 className="auth-gate__title">{title}</h1>
        <p className="auth-gate__text">{body}</p>
      </div>
    </div>
  )
}

export default function AuthGate({ children }) {
  const { authStatus, authReason, authMessage, telegramRequired } = useCurrentUser()

  if (authStatus === 'pending') {
    return (
      <AccessDenied title="Вход" body="Проверяем доступ через Telegram…" />
    )
  }

  if (authStatus === 'denied') {
    if (authReason === 'not_telegram') {
      return (
        <AccessDenied
          title="Только из Telegram"
          body="Откройте мини-приложение из чата с ботом. В обычном браузере доступ закрыт."
        />
      )
    }
    if (telegramRequired) {
      return (
        <AccessDenied
          title="Доступ запрещён"
          body={authMessage || 'Ваш Telegram-аккаунт не в списке семьи или подпись недействительна.'}
        />
      )
    }
    return <AccessDenied title="Нет доступа" body={authMessage || 'Не удалось войти.'} />
  }

  return children
}