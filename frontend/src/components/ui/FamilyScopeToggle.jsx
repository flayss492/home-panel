import Toggle from './Toggle'

export default function FamilyScopeToggle({ id, showAllUsers, onChange }) {
  return (
    <Toggle
      id={id}
      checked={showAllUsers}
      onChange={onChange}
      label="Вся семья"
      hint={showAllUsers ? 'Записи всех' : 'Только ваши'}
    />
  )
}