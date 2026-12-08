const tg = typeof window !== 'undefined' ? window.Telegram?.WebApp : undefined

export const isTelegramMiniApp = Boolean(tg?.initData)

const DESKTOP_PLATFORMS = new Set(['macos', 'tdesktop', 'web', 'weba', 'webk', 'unigram'])

const INSET_SIDES = ['top', 'bottom', 'left', 'right']

let initialized = false

/** Мобильная раскладка в Mini App (телефон), не десктопный клиент Telegram. */
export function isTelegramMobileShell() {
  if (!isTelegramMiniApp || !tg) return false
  const platform = tg.platform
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

function applySafeAreas() {
  if (!tg) return
  setInsetVars('device', tg.safeAreaInset)
  setInsetVars('content', tg.contentSafeAreaInset)
}

function applyViewport() {
  if (!tg) return
  const stable = tg.viewportStableHeight
  const height = tg.viewportHeight
  if (stable) {
    document.documentElement.style.setProperty('--tg-viewport-stable-height', `${stable}px`)
  }
  if (height) {
    document.documentElement.style.setProperty('--tg-viewport-height', `${height}px`)
  }
}

function applyChromeColors() {
  if (!tg) return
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

function bindWebAppEvents() {
  if (!tg?.onEvent) return
  const refreshInsets = () => {
    applySafeAreas()
  }
  const refreshViewport = () => {
    applyViewport()
  }
  tg.onEvent('safeAreaChanged', refreshInsets)
  tg.onEvent('contentSafeAreaChanged', refreshInsets)
  tg.onEvent('viewportChanged', refreshViewport)
}

function applyDocumentClasses() {
  const root = document.documentElement
  root.classList.add('tg-mini-app')
  if (isTelegramMobileShell()) {
    root.classList.add('tg-mobile')
  }
}

/**
 * Вызывать один раз при старте приложения (до mount React).
 * ready() также вызывается здесь.
 */
export function initTelegramWebApp() {
  if (initialized || !isTelegramMiniApp || !tg) return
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

  applyChromeColors()
  applySafeAreas()
  applyViewport()
  bindWebAppEvents()
  applyDocumentClasses()
}

export function getTelegramWebApp() {
  return tg
}