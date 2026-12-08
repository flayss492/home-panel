export const EVENT_COLORS = {
  sky: { label: 'Голубой', css: '#5b9fd4' },
  mint: { label: 'Мятный', css: '#5ec989' },
  lavender: { label: 'Сиреневый', css: '#a78bfa' },
  coral: { label: 'Коралловый', css: '#f07167' },
  amber: { label: 'Янтарный', css: '#f4b942' },
  rose: { label: 'Розовый', css: '#e879a8' },
  slate: { label: 'Серый', css: '#8b95a8' },
}

export function eventColorCss(key) {
  return EVENT_COLORS[key]?.css ?? EVENT_COLORS.sky.css
}