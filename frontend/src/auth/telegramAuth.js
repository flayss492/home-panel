import {
  ensureTelegramWebAppInit,
  getTelegramWebApp,
  initTelegramWebApp,
  isTelegramMiniApp,
} from '../telegram/initWebApp'

export { isTelegramMiniApp }

export function isTelegramAuthRequired() {
  return isTelegramMiniApp()
}

async function exchangeInitData() {
  const tg = getTelegramWebApp()
  const response = await fetch('/api/auth/telegram', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ initData: tg.initData }),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok || !data.ok) {
    const detail = data.detail
    const msg =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d?.msg ?? String(d)).join(' ')
          : data.error
    throw new Error(msg || 'Не удалось войти через Telegram')
  }
  return data.user
}

export const telegramAuthReady = (async () => {
  await ensureTelegramWebAppInit()
  initTelegramWebApp()

  if (!isTelegramMiniApp()) {
    return { ok: false, reason: 'not_telegram' }
  }
  try {
    const user = await exchangeInitData()
    return { ok: true, user }
  } catch (err) {
    console.error('Telegram auth:', err)
    return { ok: false, reason: 'auth_failed', message: err.message }
  }
})()