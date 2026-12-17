const base = (import.meta.env.VITE_API_BASE || '/api').replace(/\/+$/, '')
const noRefresh = new Set(['login/', 'register/', 'logout/', 'token/refresh/', 'csrf/'])
let csrf: Promise<string> | undefined
let refresh: Promise<void> | undefined
let generation = 0

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function detail(value: unknown): string {
  if (typeof value === 'string') return /[\u0600-\u06ff]/.test(value) ? value.slice(0, 320) : ''
  if (value && typeof value === 'object') return Object.values(value).map(detail).find(Boolean) || ''
  return ''
}

export function message(error: unknown) {
  return error instanceof ApiError ? error.message : 'ارتباط با سرور برقرار نشد. دوباره تلاش کنید.'
}

function errorMessage(status: number, response: unknown) {
  if (status >= 500) return 'سرور نتوانست درخواست را انجام دهد. کمی بعد دوباره تلاش کنید.'
  return (
    detail(response) ||
    (
      {
        400: 'اطلاعات واردشده معتبر نیست. فیلدهای فرم را بررسی کنید.',
        401: 'اطلاعات ورود صحیح نیست یا نشست شما پایان یافته است.',
        403: 'اجازهٔ این عملیات را ندارید. در صورت نیاز صفحه را تازه کنید.',
        404: 'این مورد پیدا نشد یا در دسترس شما نیست.',
        409: 'اطلاعات تغییر کرده است. صفحه را تازه کنید.',
        413: 'حجم فایل‌ها بیش از حد مجاز است.',
        429: 'تعداد درخواست‌ها زیاد است. کمی بعد دوباره امتحان کنید.',
      } as Record<number, string>
    )[status] ||
    'درخواست انجام نشد.'
  )
}

export function resetCsrf() {
  csrf = undefined
}
function csrfToken() {
  csrf ??= request<{ csrfToken: string }>('csrf/')
    .then((r) => r.csrfToken)
    .catch((e) => {
      resetCsrf()
      throw e
    })
  return csrf
}
type RequestOptions = {
  method?: 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  key?: string
  signal?: AbortSignal
  retry?: boolean
}
export async function request<T = void>(path: string, options: RequestOptions = {}): Promise<T> {
  // Route parameters must never turn into parent segments or another origin.
  if (!/^[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_-]+)*\/$/.test(path.split('?')[0]))
    throw new ApiError(400, 'مسیر درخواست معتبر نیست.')
  const { method, body, key, signal, retry = true } = options
  const headers = new Headers({ Accept: 'application/json' })
  if (method) headers.set('X-CSRFToken', await csrfToken())
  if (key) headers.set('Idempotency-Key', key)
  if (body !== undefined && !(body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const before = generation
  const response = await fetch(base + '/' + path, {
    method: method || 'GET',
    headers,
    signal,
    credentials: 'include',
    cache: 'no-store',
    redirect: 'error',
    body: body instanceof FormData ? body : JSON.stringify(body),
  })
  if (response.status === 401 && retry && !noRefresh.has(path)) {
    if (generation === before) {
      refresh ??= request('token/refresh/', { method: 'POST', retry: false })
        .then(() => {
          generation++
          resetCsrf()
        })
        .catch((e) => {
          if (e instanceof ApiError && [401, 403].includes(e.status))
            window.dispatchEvent(new Event('session-ended'))
          throw e
        })
        .finally(() => {
          refresh = undefined
        })
      await refresh
    }
    return request<T>(path, { ...options, retry: false })
  }
  if (response.status === 403) resetCsrf()
  const data =
    response.status === 204 || response.status === 205
      ? undefined
      : await response.json().catch(() => undefined)
  if (!response.ok) throw new ApiError(response.status, errorMessage(response.status, data))
  return data as T
}

export const post = <T = void>(path: string, body?: unknown, key?: string) =>
  request<T>(path, { method: 'POST', body, key })
export const save = <T>(path: string, body: unknown, id?: number) =>
  request<T>(path + (id ? id + '/' : ''), { method: id ? 'PATCH' : 'POST', body })
export const remove = (path: string) => request(path, { method: 'DELETE' })
export const endpoints = {
  location: 'search/locations/',
  event: 'events/events/',
  plan: 'plans/',
  travelogue: 'travelogues/',
}
export const routes = {
  location: '/places/',
  event: '/events/',
  plan: '/plans/',
  travelogue: '/travelogues/',
}
export function query(data: Record<string, string | number | null | undefined>) {
  const params = new URLSearchParams()
  for (const [k, v] of Object.entries(data)) if (v != null && v !== '') params.set(k, String(v))
  return params.size ? '?' + params : ''
}
export function media(path?: string | null) {
  if (!path || !/^\/api\/media\/[\w/-]+$/.test(path)) return undefined
  return base + path.slice(4)
}
export function internal(path?: unknown) {
  return typeof path === 'string' && /^\/(?!\/)[a-z0-9_/?&=.-]*$/i.test(path) && !path.includes('..')
    ? path
    : undefined
}
export function website(value: string) {
  try {
    const url = new URL(value)
    if (['https:', 'http:'].includes(url.protocol) && !url.username && !url.password) return url.href
  } catch {
    return undefined
  }
}
