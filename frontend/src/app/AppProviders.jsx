
import { QueryClientProvider } from '@tanstack/react-query'

import queryClient from './queryClient'
import AuthProvider from '../features/auth/context/AuthProvider'

function AppProviders({ children }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        {children}
      </AuthProvider>
    </QueryClientProvider>
  )
}

export default AppProviders
