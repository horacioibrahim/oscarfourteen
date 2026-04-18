/**
 * Menu store — Zustand store for dynamic menu state.
 * Covers AC-002 frontend integration.
 */

import { create } from 'zustand'
import api from '../lib/api'

export interface MenuItem {
  id: string
  label: string
  icon: string
  route: string
  order: number
  parent_id: string | null
  permissions: string[]
}

interface MenuState {
  items: MenuItem[]
  isLoading: boolean
  fetchMenus: () => Promise<void>
}

export const useMenuStore = create<MenuState>((set) => ({
  items: [],
  isLoading: false,

  fetchMenus: async () => {
    set({ isLoading: true })
    try {
      const { data } = await api.get('/menus')
      set({ items: data.items, isLoading: false })
    } catch {
      set({ isLoading: false })
    }
  },
}))
