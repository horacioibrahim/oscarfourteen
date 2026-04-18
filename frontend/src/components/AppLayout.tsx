/**
 * AppLayout — Main application shell with dynamic sidebar.
 * Covers AC-002: Menu Dinamico via Banco de Dados.
 */

import { useEffect, ReactNode } from 'react'
import { useMenuStore, MenuItem } from '../stores/menuStore'
import { useAuthStore } from '../stores/authStore'
import {
  LayoutDashboard, Settings, Users, FileText, Bot, MessageSquare,
  Menu, ChevronRight, LogOut, Database, Layers, Home, Circle,
  Scale, Briefcase, Heart, Lock, FolderOpen,
} from 'lucide-react'

const ICON_MAP: Record<string, any> = {
  LayoutDashboard, Settings, Users, FileText, Bot, MessageSquare,
  Menu, Home, Circle, Scale, Briefcase, Heart, Lock, FolderOpen,
  Database, Layers,
}

function getIcon(name: string) {
  const Icon = ICON_MAP[name] || Circle
  return <Icon size={18} />
}

interface Props {
  children: ReactNode
  currentPath: string
  onNavigate: (path: string) => void
}

export function AppLayout({ children, currentPath, onNavigate }: Props) {
  const { items, fetchMenus } = useMenuStore()
  const { user, logout } = useAuthStore()

  useEffect(() => {
    fetchMenus()
  }, [])

  // Default system menus
  const systemMenus: MenuItem[] = [
    { id: 'sys-dash', label: 'Dashboard', icon: 'LayoutDashboard', route: '/dashboard', order: -3, parent_id: null, permissions: ['admin', 'member'] },
    { id: 'sys-agents', label: 'Agents', icon: 'Bot', route: '/agents', order: -2, parent_id: null, permissions: ['admin', 'member'] },
    { id: 'sys-chat', label: 'Chat', icon: 'MessageSquare', route: '/chat', order: -1, parent_id: null, permissions: ['admin', 'member'] },
    { id: 'sys-docs', label: 'Documents', icon: 'FileText', route: '/documents', order: 0, parent_id: null, permissions: ['admin', 'member'] },
  ]

  const adminMenus: MenuItem[] = user?.role === 'admin' ? [
    { id: 'adm-menus', label: 'Menus', icon: 'Menu', route: '/admin/menus', order: 90, parent_id: null, permissions: ['admin'] },
    { id: 'adm-schemas', label: 'Schemas', icon: 'Database', route: '/admin/schemas', order: 91, parent_id: null, permissions: ['admin'] },
  ] : []

  const allMenus = [...systemMenus, ...items, ...adminMenus].sort((a, b) => a.order - b.order)

  return (
    <div className="flex h-screen bg-zinc-100 dark:bg-zinc-950">
      {/* Sidebar */}
      <aside className="w-64 bg-white dark:bg-zinc-900 border-r border-zinc-200 dark:border-zinc-800 flex flex-col">
        {/* Logo */}
        <div className="px-6 py-5 border-b border-zinc-200 dark:border-zinc-800">
          <h1 className="text-lg font-bold text-zinc-950 dark:text-zinc-50 tracking-tight flex items-center gap-2">
            <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-slate-500 to-amber-500 flex items-center justify-center text-white text-sm font-bold">S</span>
            ScaffoldAi
          </h1>
        </div>

        {/* Menu items */}
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {allMenus.map((item) => {
            const isActive = currentPath === item.route ||
              (item.route.startsWith('/entities/') && currentPath.startsWith(item.route))
            return (
              <button
                key={item.id}
                onClick={() => onNavigate(item.route)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? 'bg-slate-500 text-white shadow-sm'
                    : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800 hover:text-zinc-900 dark:hover:text-zinc-100'
                }`}
              >
                {getIcon(item.icon)}
                <span>{item.label}</span>
                {isActive && <ChevronRight size={14} className="ml-auto opacity-60" />}
              </button>
            )
          })}
        </nav>

        {/* User section */}
        <div className="border-t border-zinc-200 dark:border-zinc-800 p-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-slate-400 to-slate-600 flex items-center justify-center text-white text-sm font-bold">
              {user?.name?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100 truncate">{user?.name}</p>
              <p className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500">{user?.role}</p>
            </div>
            <button
              onClick={logout}
              className="p-2 rounded-lg text-zinc-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950 transition-colors"
              title="Logout"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto">
        <div className="p-6">
          {children}
        </div>
      </main>
    </div>
  )
}
