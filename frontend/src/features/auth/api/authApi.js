
import apiClient from '../../../services/api/apiClient'
import API_ENDPOINTS from '../../../services/api/endpoints'

export async function login(credentials) {
  const response = await apiClient.post(
    API_ENDPOINTS.auth.token,
    credentials,
  )

  return response.data
}

export async function getCurrentUser() {
  const response = await apiClient.get(
    API_ENDPOINTS.profile.current,
  )

  return response.data
}

export async function changePassword(passwordData) {
  const response = await apiClient.post(
    API_ENDPOINTS.profile.changePassword,
    passwordData,
  )

  return response.data
}

export async function refreshAccessToken(refreshToken) {
  const response = await apiClient.post(
    API_ENDPOINTS.auth.refresh,
    {
      refresh: refreshToken,
    },
  )

  return response.data
}
