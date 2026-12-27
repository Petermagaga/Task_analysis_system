
import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from 'react'

import {
  login as authenticate,
  getCurrentUser,
} from '../api/authApi'

import tokenStorage from '../../../services/api/tokenStorage'

export const AuthContext = createContext(null)

// Prevent duplicate profile requests during React StrictMode's
// development-only effect remount.
let sessionRestorePromise = null

function restoreSession() {
  if (!sessionRestorePromise) {
    sessionRestorePromise = getCurrentUser().finally(() => {
      sessionRestorePromise = null
    })
  }

  return sessionRestorePromise
}

function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  // Restore an existing authenticated session.
  useEffect(() => {
    let isMounted = true

    function handleSessionExpired() {
      if (isMounted) {
        setUser(null)
        setIsLoading(false)
      }
    }

    window.addEventListener(
      'workforce:session-expired',
      handleSessionExpired,
    )

    const hasSession =
      tokenStorage.getAccessToken() ||
      tokenStorage.getRefreshToken()

    if (!hasSession) {
      setIsLoading(false)
    } else {
      restoreSession()
        .then((profile) => {
          if (isMounted) {
            setUser(profile)
          }
        })
        .catch(() => {
          tokenStorage.clearTokens()

          if (isMounted) {
            setUser(null)
          }
        })
        .finally(() => {
          if (isMounted) {
            setIsLoading(false)
          }
        })
    }

    return () => {
      isMounted = false

      window.removeEventListener(
        'workforce:session-expired',
        handleSessionExpired,
      )
    }
  }, [])

  // Authenticate and load the user's profile.
  const login = useCallback(async (credentials) => {
    const response = await authenticate(credentials)

    tokenStorage.setTokens({
      access: response.access,
      refresh: response.refresh,
    })

    try {
      const profile = await getCurrentUser()

      setUser(profile)

      return profile
    } catch (error) {
      tokenStorage.clearTokens()
      setUser(null)

      throw error
    }
  }, [])

  // End the current session.
  const logout = useCallback(() => {
    tokenStorage.clearTokens()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({
      user,
      isLoading,
      isAuthenticated: Boolean(user),
      login,
      logout,
    }),
    [user, isLoading, login, logout],
  )

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export default AuthProvider
