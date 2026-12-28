import { Navigate, Outlet } from 'react-router-dom'
import useAuth from '../features/auth/hooks/useAuth'

function ProtectedRoute({ allowForcedPasswordChange = false }) {
  const { isAuthenticated, isLoading, user } = useAuth()

  if (isLoading) {
    return <div role="status">Checking your session...</div>
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (user.must_change_password && !allowForcedPasswordChange) {
    return <Navigate to="/change-password" replace />
  }

  return <Outlet />
}

export default ProtectedRoute