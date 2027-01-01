import { BrowserRouter, Routes, Route } from 'react-router-dom'

import DashboardPage from '../features/dashboard/pages/DashboardPage'
import NotFoundPage from '../pages/NotFoundPage'

import LoginPage from '../features/auth/pages/LoginPage'
import ChangePasswordPage from '../features/auth/pages/ChangePasswordPage'

import GuestRoute from './GuestRoute'
import ProtectedRoute from './ProtectedRoute'


function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<GuestRoute />}>
          <Route path="/login" element={<LoginPage />} />
        </Route>

        <Route
          element={
            <ProtectedRoute allowForcedPasswordChange />
          }
        >
          <Route
            path="/change-password"
            element={<ChangePasswordPage />}
          />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<DashboardPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default AppRouter