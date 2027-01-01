
import { useQuery } from '@tanstack/react-query'
import workItemsApi from '../api/workItemsApi'

function useWorkItems() {
  return useQuery({
    queryKey: ['work-items'],
    queryFn: () => workItemsApi.getWorkItems(),
  })
}

export default useWorkItems
