/** Панель под заголовком: вкладки, переключатели, суммы */
export default function PageToolbar({ children, className = '' }) {
  return <div className={`page-toolbar${className ? ` ${className}` : ''}`}>{children}</div>
}