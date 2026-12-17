import { useEffect, useRef, useState } from 'react'
import { ApiError, message, query, request } from './api'
import type { Page } from '../types'

export type Resource<T> = { data?: T; error?: string; reload: () => void }
export function useResource<T>(path: string | null): Resource<T> {
  const [rev, refresh] = useState(0)
  const [state, set] = useState<{ path: string; data?: T; error?: string }>()
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    request<T>(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) set({ path, data })
      })
      .catch((e) => {
        if (!controller.signal.aborted) set({ path, error: message(e) })
      })
    return () => controller.abort()
  }, [path, rev])
  const active = state?.path === path ? state : undefined
  return { data: active?.data, error: active?.error, reload: () => refresh((n) => n + 1) }
}

export function usePage<T>(
  path: string | null,
  filters: Record<string, string | number | null | undefined> = {},
) {
  const base = path && path + query(filters)
  const [current, change] = useState({ base, page: 1 })
  const page = current.base === base ? current.page : 1
  const result = useResource<Page<T>>(path ? path + query({ ...filters, page }) : null)
  return { ...result, page, setPage: (n: number) => change({ base, page: Math.max(n, 1) }) }
}

export function useTask() {
  const working = useRef(false)
  const [pending, busy] = useState(false)
  const [error, fail] = useState('')
  const [success, done] = useState('')
  async function run(action: () => Promise<unknown>, confirmation = '') {
    if (working.current) return
    working.current = true
    busy(true)
    fail('')
    done('')
    try {
      await action()
      done(confirmation)
    } catch (e) {
      fail(message(e))
    } finally {
      working.current = false
      busy(false)
    }
  }
  return { pending, error, success, run }
}

export function invalid(message: string): never {
  throw new ApiError(400, message)
}
export const value = (form: FormData, name: string) => String(form.get(name) || '').trim()
export const optional = (form: FormData, name: string) => value(form, name) || null
export const number = (form: FormData, name: string) =>
  optional(form, name) === null ? null : Number(value(form, name))
export function validatePhotos(form: FormData, field = 'photos', max = 6) {
  const files = form.getAll(field).filter((file): file is File => file instanceof File && !!file.name)
  if (!files.length) form.delete(field)
  if (files.length > max) invalid('حداکثر ' + max.toLocaleString('fa-IR') + ' تصویر انتخاب کنید.')
  if (
    files.some(
      (f) => !['image/jpeg', 'image/webp', 'image/png'].includes(f.type) || f.size > 4 * 1024 * 1024,
    )
  )
    invalid('تصویر باید JPEG، PNG یا WebP و حداکثر ۴ مگابایت باشد.')
}
export function matchPassword(form: FormData, name = 'password') {
  if (form.get(name) !== form.get(name + '2')) invalid('رمز عبور و تکرار آن یکسان نیستند.')
}
