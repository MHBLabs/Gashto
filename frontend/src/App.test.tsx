import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import App from './App'
import { AuthContext } from './services/auth'
import { resetCsrf } from './services/api'
import { Favorite } from './components/common/UI'
import { Book } from './pages/Reservations'
import Plans from './pages/Plans'
import type { User } from './types'

const user: User = {
  id: 1,
  user_id: 1,
  username: 'fixture',
  email: '',
  first_name: '',
  last_name: '',
  is_staff: false,
  avatar: null,
  city: '',
  phone_number: '',
  birth_date: null,
  bio: '',
}
const auth = { user, loading: false, error: '', logout: async () => {}, reload: async () => {} }
const json = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } })
const page = (results: unknown[]) => json({ results, count: results.length, next: null, previous: null })
beforeEach(() => {
  resetCsrf()
  vi.stubGlobal('scrollTo', vi.fn())
  vi.stubGlobal('localStorage', { removeItem: vi.fn(), setItem: vi.fn() })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  history.replaceState(null, '', '/')
})

it('redirects guests, logs in with cookies, and returns to a protected route', async () => {
  let signed = false
  const fetch = vi.fn(async (url: string, opts: RequestInit) => {
    switch (url) {
      case '/api/session/':
        return json(signed ? user : { user: null })
      case '/api/csrf/':
        return json({ csrfToken: 'test' })
      case '/api/login/':
        signed =
          opts.credentials === 'include' && new Headers(opts.headers).get('X-CSRFToken') === 'test'
        return json({ username: user.username })
      case '/api/notifications/unread/':
        return json({ count: 2 })
      case '/api/saved/?page=1':
        return page([{ id: 1, target_id: 2, title: 'باغ آزمایشی', type: 'location' }])
      default:
        return json({}, 404)
    }
  })
  vi.stubGlobal('fetch', fetch)
  history.replaceState(null, '', '/saved')
  render(<App />)
  const input = await screen.findByLabelText('نام کاربری', {}, { timeout: 8000 })
  fireEvent.change(input, { target: { value: 'fixture' } })
  fireEvent.change(screen.getByLabelText('رمز عبور'), { target: { value: 'fixture-only' } })
  fireEvent.click(screen.getByRole('button', { name: 'ورود' }))
  expect(await screen.findByText('باغ آزمایشی', {}, { timeout: 5000 })).toBeTruthy()
  expect(location.pathname).toBe('/saved')
  expect(localStorage.removeItem).toHaveBeenCalledWith('access_token')
  expect(localStorage.removeItem).toHaveBeenCalledWith('refresh_token')
  expect(localStorage.setItem).not.toHaveBeenCalled()
})

it('validates matching passwords locally and waits for verification before entry', async () => {
  let submitted = false
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      if (url.endsWith('session/')) return json({ user: null })
      if (url.endsWith('csrf/')) return json({ csrfToken: 'test' })
      if (url.endsWith('register/')) {
        submitted = true
        return json({}, 202)
      }
      return json({}, 400)
    }),
  )
  history.replaceState(null, '', '/register')
  render(<App />)
  const name = await screen.findByLabelText('نام کاربری', {}, { timeout: 5000 })
  const fill = (input: HTMLElement, value: string) => fireEvent.change(input, { target: { value } })
  fill(name, 'fixture')
  fill(screen.getByLabelText('ایمیل یا شمارهٔ موبایل'), 'fixture@example.invalid')
  fill(screen.getByLabelText('رمز عبور'), 'test-password-one')
  fill(screen.getByLabelText('تکرار رمز عبور'), 'test-password-two')
  fireEvent.click(screen.getByText('دریافت کد تأیید'))
  expect((await screen.findByRole('alert')).textContent).toContain('یکسان نیستند')
  expect(submitted).toBe(false)
  fill(screen.getByLabelText('تکرار رمز عبور'), 'test-password-one')
  fireEvent.click(screen.getByText('دریافت کد تأیید'))
  expect(await screen.findByLabelText('کد تأیید')).toBeTruthy()
  expect(submitted).toBe(true)
  expect(location.pathname).toBe('/register')
})

it('saves and removes the correct target on the card', async () => {
  const fetch = vi.fn(async (url: string) =>
    url.endsWith('/csrf/') ? json({ csrfToken: 'test' }) : json({}),
  )
  vi.stubGlobal('fetch', fetch)
  render(
    <MemoryRouter>
      <AuthContext.Provider value={auth}>
        <Favorite item={{ id: 42, is_saved: false }} kind="event" />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
  const driver = userEvent.setup()
  await driver.click(screen.getByRole('button', { name: 'ذخیره' }))
  await driver.click(await screen.findByRole('button', { name: 'حذف از ذخیره‌ها' }))
  expect(await screen.findByRole('button', { name: 'ذخیره' })).toBeTruthy()
  expect(fetch).toHaveBeenCalledWith(
    '/api/saved/',
    expect.objectContaining({ method: 'POST', body: JSON.stringify({ type: 'event', target_id: 42 }) }),
  )
  expect(fetch).toHaveBeenCalledWith(
    '/api/saved/event/42/',
    expect.objectContaining({ method: 'DELETE' }),
  )
})

it('preserves selected stop order after moving a stop and creates a private plan', async () => {
  const places = [
    { id: 1, name: 'باغ', city: 'تهران' },
    { id: 2, name: 'موزه', city: 'تهران' },
  ]
  let payload: Record<string, unknown> | null = null
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, opts: RequestInit) => {
      if (url.endsWith('/csrf/')) return json({ csrfToken: 'test' })
      if (url.endsWith('/plans/')) {
        payload = JSON.parse(String(opts.body))
        return json({ id: 1 }, 201)
      }
      const item = places.find((p) => url.endsWith('/' + p.id + '/'))
      return item ? json(item) : page(places)
    }),
  )
  render(
    <MemoryRouter>
      <AuthContext.Provider value={auth}>
        <Plans edit />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
  fireEvent.change(screen.getByLabelText('عنوان برنامه'), { target: { value: 'گردش' } })
  const [first, second] = screen.getAllByRole('group')
  fireEvent.click(await within(first).findByText('باغ · تهران'))
  fireEvent.click(await within(second).findByText('موزه · تهران'))
  fireEvent.click(within(second).getByRole('button', { name: 'انتقال به بالا' }))
  fireEvent.click(screen.getByRole('button', { name: 'ذخیرهٔ برنامه' }))
  await waitFor(() =>
    expect(payload).toMatchObject({ is_public: false, stops: [{ location: 2 }, { location: 1 }] }),
  )
})

it('keeps the booking key after a network failure and enforces the slot guest limit', async () => {
  const keys: string[] = []
  const slot = {
    id: 3,
    location: 4,
    location_name: 'مکان تست',
    event: null,
    date: '2030-01-02',
    start_time: '14:00',
    end_time: '15:00',
    capacity: 8,
    remaining: 2,
    min_guests: 1,
    max_guests: 5,
    cancel_hours: 4,
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, opts: RequestInit) => {
      if (url.endsWith('/csrf/')) return json({ csrfToken: 'test' })
      if (url.endsWith('/reservations/')) {
        keys.push(new Headers(opts.headers).get('Idempotency-Key') || '')
        if (keys.length === 1) throw new Error('test network failure')
        return json({ id: 5 }, 201)
      }
      return page([slot])
    }),
  )
  render(
    <MemoryRouter initialEntries={['/book?location=4']}>
      <Book />
    </MemoryRouter>,
  )
  fireEvent.click(await screen.findByRole('button', { name: /مکان تست/ }))
  const guests = screen.getByLabelText('تعداد مهمان‌ها')
  expect(guests.getAttribute('max')).toBe('2')
  fireEvent.click(screen.getByRole('button', { name: 'ثبت رزرو' }))
  expect(await screen.findByRole('alert')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'ثبت رزرو' }))
  await waitFor(() => expect(keys).toHaveLength(2))
  expect(keys[0]).toBeTruthy()
  expect(keys[1]).toBe(keys[0])
})
