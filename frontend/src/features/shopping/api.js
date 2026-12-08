import { createResource } from '../../api/createResource'
import { api } from '../../api/client'

export const shopping = createResource('/api/shopping', 'shopping')
export const clearDone = () => api.delete('/api/shopping/done/clear')
