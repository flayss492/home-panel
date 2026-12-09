const LEADS = [
  { key: 'notify_24h', label: 'За 24 часа' },
  { key: 'notify_1h', label: 'За час' },
  { key: 'notify_5m', label: 'За 5 мин' },
]

export function emptyNotify() {
  return {
    notify_enabled: false,
    notify_24h: false,
    notify_1h: false,
    notify_5m: false,
    notify_all: false,
  }
}

export function notifyFrom(source, { everyone = false } = {}) {
  const next = {
    notify_enabled: !!source?.notify_enabled,
    notify_24h: !!source?.notify_24h,
    notify_1h: !!source?.notify_1h,
    notify_5m: !!source?.notify_5m,
  }
  if (everyone) next.notify_all = !!source?.notify_all
  return next
}

function enableNotify(prev, enabled) {
  if (!enabled) return { ...prev, notify_enabled: false }
  const any = prev.notify_24h || prev.notify_1h || prev.notify_5m
  if (any) return { ...prev, notify_enabled: true }
  return {
    ...prev,
    notify_enabled: true,
    notify_24h: true,
    notify_1h: true,
    notify_5m: true,
  }
}

export function clockValue(value) {
  if (!value) return '09:00'
  return String(value).slice(0, 5)
}

export default function NotifyFields({
  id,
  value,
  onChange,
  showTime = false,
  time = '09:00',
  onTimeChange,
  disabled = false,
  hint = null,
  showEveryone = false,
  hideLeads = false,
}) {
  const pack = (source) => notifyFrom(source, { everyone: showEveryone })
  const setEnabled = (enabled) => onChange(pack(enableNotify(value, enabled)))

  return (
    <div className="notify-fields">
      <label className="notify-fields__switch" htmlFor={id}>
        <input
          id={id}
          type="checkbox"
          checked={!!value.notify_enabled}
          disabled={disabled}
          onChange={(e) => setEnabled(e.target.checked)}
        />
        <span>Уведомления</span>
      </label>
      {hint ? <p className="notify-fields__hint">{hint}</p> : null}
      {value.notify_enabled && !hideLeads ? (
        <div className="notify-fields__leads" role="group" aria-label="Когда уведомить">
          {showTime ? (
            <label className="notify-fields__time">
              <span>Время</span>
              <input
                type="time"
                value={clockValue(time)}
                disabled={disabled}
                onChange={(e) => onTimeChange?.(e.target.value || '09:00')}
                aria-label="Время напоминания"
              />
            </label>
          ) : null}
          {LEADS.map((lead) => (
            <label
              key={lead.key}
              className={`notify-fields__lead${value[lead.key] ? ' notify-fields__lead--on' : ''}`}
            >
              <input
                type="checkbox"
                checked={!!value[lead.key]}
                disabled={disabled}
                onChange={(e) => onChange(pack({ ...value, [lead.key]: e.target.checked }))}
              />
              {lead.label}
            </label>
          ))}
          {showEveryone ? (
            <label
              className={`notify-fields__lead${value.notify_all ? ' notify-fields__lead--on' : ''}`}
            >
              <input
                type="checkbox"
                checked={!!value.notify_all}
                disabled={disabled}
                onChange={(e) => onChange(pack({ ...value, notify_all: e.target.checked }))}
              />
              Уведомить всех
            </label>
          ) : null}
        </div>
      ) : null}
      {value.notify_enabled && showEveryone ? (
        <p className="notify-fields__audience">
          {value.notify_all ? 'Придёт в общий чат.' : 'Придёт в личные сообщения.'}
        </p>
      ) : null}
    </div>
  )
}
