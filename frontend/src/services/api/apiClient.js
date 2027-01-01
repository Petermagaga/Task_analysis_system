
import axios from 'axios'
import tokenStorage from './tokenStorage'
import API_ENDPOINTS from './endpoints'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
})

let refreshPromise = null

function notifySessionExpired() {
  tokenStorage.clearTokens()

  window.dispatchEvent(new Event('workforce:session-expired'))
}

async function refreshAccessToken() {
  const refresh = tokenStorage.getRefreshToken()

  if (!refresh) {
    throw new Error('No refresh token available.')
  }

  const baseURL = apiClient.defaults.baseURL

  const refreshUrl = `${baseURL.replace(/\/?$/, '/')}${API_ENDPOINTS.auth.refresh}`

  const response = await axios.post(
    refreshUrl,
    { refresh },
    {
      timeout: apiClient.defaults.timeout,
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
    },
  )

  if (!response.data.access) {
    throw new Error('The refresh response did not contain an access token.')
  }

  tokenStorage.setTokens({
    access: response.data.access,
    refresh: response.data.refresh,
  })

  return response.data.access
}

// Attach the access token to outgoing requests.
apiClient.interceptors.request.use((config) => {
  const accessToken = tokenStorage.getAccessToken()

  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }

  return config
})

// Handle expired access tokens.
apiClient.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config

    if (!originalRequest || error.response?.status !== 401) {
      return Promise.reject(error)
    }

    const isAuthEndpoint = [
      API_ENDPOINTS.auth.token,
      API_ENDPOINTS.auth.refresh,
    ].some((endpoint) => originalRequest.url?.includes(endpoint))

    if (isAuthEndpoint) {
      return Promise.reject(error)
    }

    if (originalRequest._retry) {
      notifySessionExpired()
      return Promise.reject(error)
    }

    const refreshToken = tokenStorage.getRefreshToken()

    if (!refreshToken) {
      notifySessionExpired()
      return Promise.reject(error)
    }

    originalRequest._retry = true

    try {
      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null
        })
      }

      const newAccessToken = await refreshPromise

      originalRequest.headers.Authorization = `Bearer ${newAccessToken}`

      return apiClient(originalRequest)
    } catch (refreshError) {
      notifySessionExpired()
      return Promise.reject(refreshError)
    }


  },
)

export default apiClient
