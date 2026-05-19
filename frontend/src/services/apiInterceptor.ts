import axios, {AxiosError, InternalAxiosRequestConfig} from 'axios'

export type ApiErrorPayload = {
  detail?: string
  message?: string
  non_field_errors?: string[]
}

export type ApiAxiosError = AxiosError<ApiErrorPayload> & {
  friendlyMessage?: string
  isNetworkError?: boolean
}

const addTrailingSlash = (url: string) => {
  const [pathname, query] = url.split('?')

  if (!pathname || pathname.endsWith('/')) return url

  return `${pathname}/${query ? `?${query}` : ''}`
}

const getPayloadMessage = (data: ApiErrorPayload | undefined) => {
  if (!data) return undefined
  if (typeof data.detail === 'string' && data.detail.trim()) return data.detail
  if (typeof data.message === 'string' && data.message.trim()) return data.message
  if (Array.isArray(data.non_field_errors) && data.non_field_errors.length > 0) {
    return data.non_field_errors.join('\n')
  }
  return undefined
}

export const apiRequestInterceptor = (config: InternalAxiosRequestConfig) => {
  if (config.url) config.url = addTrailingSlash(config.url)
  return config
}

export const apiResponseErrorInterceptor = (error: unknown) => {
  if (!axios.isAxiosError(error)) {
    console.error('[API] Unexpected non-Axios error', error)
    return Promise.reject(new Error('Unexpected application error.'))
  }

  const apiError = error as ApiAxiosError
  const status = apiError.response?.status
  const payloadMessage = getPayloadMessage(apiError.response?.data)

  if (!apiError.response) {
    apiError.isNetworkError = true
    apiError.friendlyMessage = 'Network error: cannot reach backend. Please check if the server is running.'

    console.error('[API] Network failure', {
      message: apiError.message,
      method: apiError.config?.method,
      url: apiError.config?.url,
    })

    return Promise.reject(apiError)
  }

  if (status && status >= 500) {
    apiError.friendlyMessage = payloadMessage ?? 'Server error. Please try again in a moment.'
  } else {
    apiError.friendlyMessage = payloadMessage ?? apiError.message ?? 'Request failed.'
  }

  console.error('[API] Request failed', {
    status,
    method: apiError.config?.method,
    url: apiError.config?.url,
    friendlyMessage: apiError.friendlyMessage,
    data: apiError.response?.data,
  })

  return Promise.reject(apiError)
}
