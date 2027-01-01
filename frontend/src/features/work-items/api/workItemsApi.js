
import apiClient from '../../../services/api/apiClient'
import API_ENDPOINTS from '../../../services/api/endpoints'

const workItemsApi = {
  async getWorkItems() {
    const response = await apiClient.get(
      API_ENDPOINTS.workItems.list,
    )

    return response.data
  },
}

export default workItemsApi
