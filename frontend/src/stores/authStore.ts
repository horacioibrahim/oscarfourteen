/**
 * Auth store — Zustand store for authentication state.
 * Covers AC-001 frontend integration.
 */

import { create } from 'zustand'
import api from '../lib/api'

interface User {
  id: string
  email: string
  name: string
  role: string
  tenant_id: string
  is_active: boolean
}

interface AuthState {
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean

  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string, tenantName?: string) => Promise<void>
  logout: () => void
  fetchUser: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoading: false,
  isAuthenticated: !!localStorage.getItem('access_token'),

  login: async (email, password) => {
    set({ isLoading: true })
    try {
      const { data } = await api.post('/auth/login', { email, password })
      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('refresh_token', data.refresh_token)
      set({ isAuthenticated: true })
      // Fetch user profile
      const me = await api.get('/auth/me')
      set({ user: me.data, isLoading: false })
    } catch (err: any) {
      set({ isLoading: false })
      throw new Error(err.response?.data?.detail || 'Login failed')
    }
  },

  register: async (name, email, password, tenantName) => {
    set({ isLoading: true })
    try {
      const { data } = await api.post('/auth/register', {
        name,
        email,
        password,
        tenant_name: tenantName || '',
      })
      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('refresh_token', data.refresh_token)
      set({ isAuthenticated: true })
      const me = await api.get('/auth/me')
      set({ user: me.data, isLoading: false })
    } catch (err: any) {
      set({ isLoading: false })
      throw new Error(err.response?.data?.detail || 'Registration failed')
    }
  },

  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    set({ user: null, isAuthenticated: false })
  },

  fetchUser: async () => {
    try {
      const { data } = await api.get('/auth/me')
      set({ user: data, isAuthenticated: true })
    } catch {
      set({ user: null, isAuthenticated: false })
    }
  },
}))
