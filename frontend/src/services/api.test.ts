import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { internal, media, post, query, request, resetCsrf, website } from './api'
import { amount, dateFa, prices } from './format'
import { validatePhotos } from './hooks'

const json = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } })
beforeEach(resetCsrf)
afterEach(() => vi.unstubAllGlobals())

describe('cookie API client', () => {
  it('sends CSRF and credentials without exposing JWTs or changing the idempotency key', async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(json({ csrfToken: 'test-only' }))
      .mockResolvedValueOnce(json({ id: 42 }, 201))
    vi.stubGlobal('fetch', fetch)
    await expect(post('reservations/', { guests: 2 }, 'retry-key')).resolves.toEqual({ id: 42 })
    expect(fetch.mock.calls[0][0]).toBe('/api/csrf/')
    const [url, opts] = fetch.mock.calls[1]
    expect(url).toBe('/api/reservations/')
    expect(opts.credentials).toBe('include')
    expect(opts.headers.get('X-CSRFToken')).toBe('test-only')
    expect(opts.headers.get('Idempotency-Key')).toBe('retry-key')
    expect(opts.headers.has('Authorization')).toBe(false)
  })
  it('shares one rotation for simultaneous expired requests', async () => {
    let initial = 2,
      rotations = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/csrf/')) return json({ csrfToken: 'test-only' })
        if (url.endsWith('/token/refresh/')) {
          rotations++
          return json({})
        }
        return initial-- > 0 ? json({}, 401) : json({ success: true })
      }),
    )
    expect(await Promise.all([request('profile/'), request('saved/')])).toEqual([
      { success: true },
      { success: true },
    ])
    expect(rotations).toBe(1)
  })
  it('ends a revoked session once and stops retrying', async () => {
    const ended = vi.fn()
    window.addEventListener('session-ended', ended, { once: true })
    const fetch = vi.fn(async (url: string) =>
      url.endsWith('csrf/') ? json({ csrfToken: 'test' }) : json({}, 401),
    )
    vi.stubGlobal('fetch', fetch)
    await expect(request('profile/')).rejects.toMatchObject({ status: 401 })
    expect(ended).toHaveBeenCalledTimes(1)
    expect(fetch).toHaveBeenCalledTimes(3)
  })
  it('does not silently retry forbidden actions or bad passwords', async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(json({ csrfToken: 'test' }))
      .mockResolvedValueOnce(json({}, 401))
      .mockResolvedValueOnce(json({}, 403))
    vi.stubGlobal('fetch', fetch)
    await expect(post('login/', {})).rejects.toMatchObject({ status: 401 })
    await expect(post('plans/', {})).rejects.toMatchObject({ status: 403 })
    expect(fetch).toHaveBeenCalledTimes(3)
  })
  it('keeps form uploads multipart without an incorrect boundary', async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(json({ csrfToken: 'test' }))
      .mockResolvedValueOnce(json({}))
    vi.stubGlobal('fetch', fetch)
    const form = new FormData()
    form.append('photos', new File(['fixture'], 'sample.png', { type: 'image/png' }))
    await post('travelogues/', form)
    const opts = fetch.mock.calls[1][1]
    expect(opts.headers.has('Content-Type')).toBe(false)
    expect(opts.body).toBe(form)
  })
})
describe('safe links and formatting', () => {
  it('disallows external redirects, non-http URLs and arbitrary media paths', async () => {
    for (const url of [
      '//example.org',
      '/\\example.org',
      'javascript:alert(1)',
      '/../admin',
      '/ /example.org',
    ])
      expect(internal(url)).toBeUndefined()
    expect(internal('/reservations/12')).toBe('/reservations/12')
    expect(website('data:text/plain,foo')).toBeUndefined()
    expect(website('https://user:pass@example.org')).toBeUndefined()
    expect(website('https://example.org')).toBe('https://example.org/')
    expect(media('/api/media/location/19/')).toBe('/api/media/location/19/')
    expect(media('/api/media/../admin')).toBeUndefined()
    await expect(request('events/../login/')).rejects.toMatchObject({ status: 400 })
  })
  it('keeps zero distinct from a missing price and sends zero as a valid filter', () => {
    expect(amount(0)).toBe('رایگان')
    expect(prices(null, null)).toBe('هزینه نامشخص')
    expect(query({ q: '', budget: 0, city: null })).toBe('?budget=0')
  })
  it('renders Jalali dates and rolls over at Tehran midnight', () => {
    expect(dateFa('2025-03-21')).toContain('فروردین ۱۴۰۴')
    expect(dateFa('2025-03-20T21:00:00Z')).toBe(dateFa('2025-03-21'))
  })
  it('rejects invalid photo types and too many files before upload', () => {
    const f = new FormData()
    f.append('photos', new File(['fixture'], 'test.svg', { type: 'image/svg+xml' }))
    expect(() => validatePhotos(f)).toThrow()
    f.delete('photos')
    for (let i = 0; i < 7; i++) f.append('photos', new File(['x'], 'test.png', { type: 'image/png' }))
    expect(() => validatePhotos(f)).toThrow()
  })
})
