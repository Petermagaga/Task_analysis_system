
const API_ENDPOINTS = {
  auth: {
    token: 'auth/token/',
    refresh: 'auth/token/refresh/',
  },

  profile: {
    current: 'company/profile/',
    changePassword: 'company/change-password/',
  },

  workItems: {
    list: 'work-items/',
    detail: (id) => `work-items/${id}/`,
    transition: (id) => `work-items/${id}/transition/`,
    startExecution: (id) => `work-items/${id}/executions/start/`,
  },

  executions: {
    stop: (id) => `work-items/executions/${id}/stop/`,
  },

  outcomes: {
    list: (workItemId) => `work-items/${workItemId}/outcomes/`,
    confirm: (id) => `work-items/outcomes/${id}/confirm/`,
    attachExecution: (id) => `work-items/outcomes/${id}/executions/`,
  },
}

export default API_ENDPOINTS
