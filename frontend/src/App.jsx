import { Route, Routes } from 'react-router-dom'
import Layout from './components/layout/Layout'
import Dashboard from './pages/Dashboard'
import ShoppingPage from './features/shopping/ShoppingPage'
import ExpensesPage from './features/expenses/ExpensesPage'
import TasksPage from './features/tasks/TasksPage'
import EventsPage from './features/events/EventsPage'
import PetsPage from './features/pets/PetsPage'
import DiscountCardsPage from './features/discount-cards/DiscountCardsPage'
import UtilitiesPage from './features/utilities/UtilitiesPage'
import PlaceholderPage from './pages/PlaceholderPage'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="shopping" element={<ShoppingPage />} />
        <Route path="expenses" element={<ExpensesPage />} />
        <Route path="tasks" element={<TasksPage />} />
        <Route path="events" element={<EventsPage />} />
        <Route path="pets" element={<PetsPage />} />
        <Route path="discount-cards" element={<DiscountCardsPage />} />
        <Route path="utilities" element={<UtilitiesPage />} />
        <Route
          path="recipes"
          element={<PlaceholderPage title="Рецепты" hint="Семейная кулинарная книга" />}
        />
        <Route
          path="cloud-files"
          element={
            <PlaceholderPage title="Облачные файлы" hint="Документы и файлы для всех" />
          }
        />
      </Route>
    </Routes>
  )
}
