import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { AuthContext } from '../services/auth'
import { request, message, post, resetCsrf, ApiError } from '../services/api'
import type { User } from '../types'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const version = useRef(0)
  const clear = useCallback(() => {
    ++version.current
    resetCsrf()
    setUser(null)
    setError('')
    setLoading(false)
  }, [])
  const reload = useCallback(async () => {
    const index = ++version.current
    try {
      const session = await request<User | { user: null }>('session/')
      if (index === version.current) {
        setUser(session && 'username' in session ? session : null)
        setError('')
      }
    } catch (e) {
      if (index !== version.current) return
      setUser(null)
      setError(e instanceof ApiError && e.status === 401 ? '' : message(e))
    } finally {
      if (index === version.current) setLoading(false)
    }
  }, [])
  useEffect(() => {
    // Old releases kept credentials in browser storage. Discard them on upgrade.
    try {
      for (const key of ['access_token', 'refresh_token']) localStorage.removeItem(key)
    } catch {
      /* Storage can be disabled. Cookies still work. */
    }
    window.addEventListener('session-ended', clear)
    const timer = setTimeout(() => void reload(), 0)
    return () => {
      clearTimeout(timer)
      window.removeEventListener('session-ended', clear)
    }
  }, [clear, reload])
  async function logout() {
    await post('logout/')
    clear()
  }
  return (
    <AuthContext.Provider value={{ user, loading, error, reload, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
