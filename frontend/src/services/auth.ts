import { createContext, useContext } from 'react'
import type { User } from '../types'

type Session = {
  user: User | null
  loading: boolean
  error: string
  reload: () => Promise<void>
  logout: () => Promise<void>
}
export const AuthContext = createContext<Session | null>(null)
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('AuthProvider missing')
  return value
}
export type Purpose = 'register' | 'login' | 'recover' | 'contact'
