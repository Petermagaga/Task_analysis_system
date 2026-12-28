import { Navigate, Outlet } from 'react-router-dom'
import useAuth from '../features/auth/hooks/useAuth'

function GuestRoute() {
  const { isAuthenticated, isLoading, user } = useAuth()

  if (isLoading) {
    return <div role="status">Checking your session...</div>
  }

  if (isAuthenticated) {
    return (
      <Navigate
        to={user.must_change_password ? '/change-password' : '/'}
        replace
      />
    )
  }

  return <Outlet />
}

export default GuestRoute