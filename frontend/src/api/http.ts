import i18n from '../i18n'

type ApiErrorBody = {
  code?: string
  detail?: string
  errors?: unknown[]
}

export class ApiError extends Error {
  status: number
  code?: string
  detail?: string
  errors?: unknown[]

  constructor(
    status: number,
    code?: string,
    detail?: string,
    errors?: unknown[],
  ) {
    super(detail ?? `HTTP ${status}`)

    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.detail = detail
    this.errors = errors
  }

  get translatedMessage(): string {
    if (this.code) {
      const translationKey = `apiErrors.${this.code}`
      if (i18n.exists(translationKey)) {
        return i18n.t(translationKey)
      }
    }

    return this.detail || i18n.t('apiErrors.default')
  }
}

export async function apiFetch<T>(
  url: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers)

  headers.set('X-Requested-With', 'ediflow')

  const response = await fetch(url, {
    ...options,
    credentials: 'include',
    headers,
  })

  const responseText =
    response.status === 204 ? '' : await response.text()

  let body: unknown

  if (responseText) {
    try {
      body = JSON.parse(responseText)
    } catch {
      body = responseText
    }
  }

  if (!response.ok) {
    const errorBody =
      typeof body === 'object' && body !== null
        ? (body as ApiErrorBody)
        : undefined

    throw new ApiError(
      response.status,
      errorBody?.code,
      errorBody?.detail,
      errorBody?.errors,
    )
  }

  return body as T
}
