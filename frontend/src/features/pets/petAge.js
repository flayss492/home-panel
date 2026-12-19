/** Подпись возраста с API (birth_date на клиенте не пересчитываем). */
export function formatPetAgeLabel(home) {
  if (home?.age_label) return home.age_label
  return null
}

export function birthDateToInputValue(isoDate) {
  if (!isoDate || typeof isoDate !== 'string') return ''
  return isoDate.slice(0, 10)
}