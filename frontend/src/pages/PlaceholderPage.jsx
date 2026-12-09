import { Empty, PageHead } from '../components/ui/Parts'

export default function PlaceholderPage({ title, hint }) {
  return (
    <div>
      <PageHead title={title} hint={hint} />
      <Empty>Раздел в разработке — скоро появится здесь.</Empty>
    </div>
  )
}