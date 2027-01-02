import { useMutation, useQueryClient } from '@tanstack/react-query'
import workItemsApi from '../api/workItemsApi'

function useCreateWorkItem() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: workItemsApi.createWorkItem,

    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ['work-items'],
      })
    },
  })
}

export default useCreateWorkItem