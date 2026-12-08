const DESKTOP_PLATFORMS = new Set(['macos', 'tdesktop', 'web', 'weba', 'webk', 'unigram'])

const INSET_SIDES = ['top', 'bottom', 'left', 'right']

let initialized = false
let eventsBound = false

export function getTelegramWebApp() {
  if (typeof window === 'undefined') return undefined
  return window.Telegram?.WebApp
}

/** Mini App с подписанным initData (для авторизации). */
export function isTelegramMiniApp() {
  return Boolean(getTelegramWebApp()?.initData)
}

/** Клиент Telegram (для вёрстки и safe area), даже до обмена initData. */
export function isTelegramClient() {
  const tg = getTelegramWebApp()
  if (!tg) return false
  if (tg.initData) return true
  const platform = tg.platform
  return Boolean(platform && platform !== 'unknown')
}

/** Мобильная раскладка в Mini App (телефон), не десктопный клиент Telegram. */
export function isTelegramMobileShell() {
  if (!isTelegramClient()) return false
  const platform = getTelegramWebApp()?.platform
  if (!platform) return true
  return !DESKTOP_PLATFORMS.has(platform)
}

function setInsetVars(kind, inset) {
  const src = inset ?? {}
  for (const side of INSET_SIDES) {
    const px = `${Number(src[side]) || 0}px`
    const name =
      kind === 'content'
        ? `--tg-content-safe-area-inset-${side}`
        : `--tg-safe-area-inset-${side}`
    document.documentElement.style.setProperty(name, px)
  }
}

function applySafeAreas(tg) {
  setInsetVars('device', tg.safeAreaInset)
  setInsetVars('content', tg.contentSafeAreaInset)
}

function applyViewport(tg) {
  const stable = tg.viewportStableHeight
  const height = tg.viewportHeight
  if (stable) {
    document.documentElement.style.setProperty('--tg-viewport-stable-height', `${stable}px`)
  }
  if (height) {
    document.documentElement.style.setProperty('--tg-viewport-height', `${height}px`)
  }
}

function applyChromeColors(tg) {
  const header = '#171a20'
  const bg = '#0f1115'
  try {
    tg.setHeaderColor?.(header)
    tg.setBackgroundColor?.(bg)
    tg.setBottomBarColor?.(bg)
  } catch {
    /* старые клиенты */
  }
}

function bindWebAppEvents(tg) {
  if (eventsBound || !tg?.onEvent) return
  eventsBound = true
  const refreshInsets = () => {
    applySafeAreas(tg)
    applyDocumentClasses()
  }
  const refreshViewport = () => {
    applyViewport(tg)
    applyDocumentClasses()
  }
  tg.onEvent('safeAreaChanged', refreshInsets)
  tg.onEvent('contentSafeAreaChanged', refreshInsets)
  tg.onEvent('viewportChanged', refreshViewport)
}

export function applyDocumentClasses() {
  const root = document.documentElement
  if (isTelegramClient()) {
    root.classList.add('tg-mini-app')
  } else {
    root.classList.remove('tg-mini-app', 'tg-mobile')
    return
  }
  if (isTelegramMobileShell()) {
    root.classList.add('tg-mobile')
  } else {
    root.classList.remove('tg-mobile')
  }
}

export function initTelegramWebApp() {
  const tg = getTelegramWebApp()
  if (!isTelegramClient() || !tg) return false

  if (!initialized) {
    initialized = true
    tg.ready()
    tg.expand?.()
    if (typeof tg.disableVerticalSwipes === 'function') {
      try {
        tg.disableVerticalSwipes()
      } catch {
        /* не все версии */
      }
    }
    applyChromeColors(tg)
    bindWebAppEvents(tg)
  }

  applySafeAreas(tg)
  applyViewport(tg)
  applyDocumentClasses()
  return true
}

/** Повторяет init, пока WebApp не отдаст initData / viewport (типично 1–2 кадра). */
export function ensureTelegramWebAppInit() {
  if (initTelegramWebApp() && isTelegramMiniApp()) return Promise.resolve(true)

  return new Promise((resolve) => {
    let attempts = 0
    const maxAttempts = 40
    const tick = () => {
      initTelegramWebApp()
      if (isTelegramMiniApp() || attempts >= maxAttempts) {
        resolve(isTelegramClient())
        return
      }
      attempts += 1
      requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  })
}