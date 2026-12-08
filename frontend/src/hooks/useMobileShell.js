import { useEffect, useState } from 'react'
import {
  applyDocumentClasses,
  initTelegramWebApp,
  isTelegramClient,
  isTelegramMobileShell,
} from '../telegram/initWebApp'

function computeMobileShell() {
  if (isTelegramMobileShell()) return true
  if (typeof window === 'undefined') return false
  return window.matchMedia('(max-width: 900px)').matches
}

/**
 * true → нижняя навигация и одноколоночная вёрстка (телефон / Telegram mobile).
 */
export function useMobileShell() {
  const [mobileShell, setMobileShell] = useState(computeMobileShell)

  useEffect(() => {
    const sync = () => {
      initTelegramWebApp()
      applyDocumentClasses()
      setMobileShell(computeMobileShell())
    }

    sync()

    const mq = window.matchMedia('(max-width: 900px)')
    mq.addEventListener('change', sync)

    const tg = window.Telegram?.WebApp
    if (tg?.onEvent) {
      tg.onEvent('viewportChanged', sync)
      tg.onEvent('safeAreaChanged', sync)
      tg.onEvent('contentSafeAreaChanged', sync)
    }

    return () => {
      mq.removeEventListener('change', sync)
    }
  }, [])

  return {
    mobileShell,
    isTelegramClient: isTelegramClient(),
  }
}