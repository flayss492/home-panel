import { useEffect, useState } from 'react'
import { formatMoscowTime } from '../lib/format'

/** Текущее время по Москве; обновляется каждую секунду. */
export default function MoscowClock({ className = 'moscow-clock', large = false }) {
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(id)
  }, [])

  const time = formatMoscowTime(now)
  const classes = [className, large ? 'moscow-clock--large' : ''].filter(Boolean).join(' ')

  return (
    <time className={classes} dateTime={now.toISOString()} aria-label={`Сейчас в Москве, ${time}`}>
      <span className="moscow-clock__value">{time}</span>
      <span className="moscow-clock__tz">МСК</span>
    </time>
  )
}