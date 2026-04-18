/**
 * DashboardPage — Overview with stats cards.
 */

import { useEffect, useState } from 'react'
import { useAuthStore } from '../stores/authStore'
import api from '../lib/api'
import { Database, Bot, FileText, Layers } from 'lucide-react'

export function DashboardPage() {
  const { user } = useAuthStore()
  const [stats, setStats] = useState({ schemas: 0, agents: 0, documents: 0, menus: 0 })

  useEffect(() => {
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      const [schemas, agents, docs, menus] = await Promise.all([
        api.get('/schemas').catch(() => ({ data: { schemas: [] } })),
        api.get('/agents').catch(() => ({ data: { agents: [] } })),
        api.get('/documents').catch(() => ({ data: { total: 0 } })),
        api.get('/menus').catch(() => ({ data: { items: [] } })),
      ])
      setStats({
        schemas: schemas.data.schemas?.length || 0,
        agents: agents.data.agents?.length || 0,
        documents: docs.data.total || 0,
        menus: menus.data.items?.length || 0,
      })
    } catch { /* ignore */ }
  }

  const cards = [
    { label: 'Entity Schemas', value: stats.schemas, icon: Database, color: 'from-slate-500 to-slate-600' },
    { label: 'AI Agents', value: stats.agents, icon: Bot, color: 'from-amber-500 to-amber-600' },
    { label: 'Documents', value: stats.documents, icon: FileText, color: 'from-emerald-500 to-emerald-600' },
    { label: 'Menu Items', value: stats.menus, icon: Layers, color: 'from-violet-500 to-violet-600' },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">
          Welcome back, {user?.name?.split(' ')[0]} 👋
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Here's an overview of your scaffold project.
        </p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {cards.map((card) => (
          <div key={card.label} className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
            <div className="flex items-center justify-between mb-4">
              <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${card.color} flex items-center justify-center text-white`}>
                <card.icon size={20} />
              </div>
            </div>
            <p className="text-2xl font-bold text-zinc-950 dark:text-zinc-50">{card.value}</p>
            <p className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 mt-1">{card.label}</p>
          </div>
        ))}
      </div>

      {/* Quick start guide */}
      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-6">
        <h2 className="text-base font-semibold text-zinc-950 dark:text-zinc-50 mb-4">Quick Start</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { step: '1', title: 'Define Entities', desc: 'Create JSON-Schemas for your data models via Admin > Schemas.' },
            { step: '2', title: 'Configure Agents', desc: 'Set up AI agents with prompts, models, and skill hierarchies.' },
            { step: '3', title: 'Upload Documents', desc: 'Add documents for RAG — they auto-index for AI search.' },
          ].map((item) => (
            <div key={item.step} className="flex gap-3">
              <span className="w-7 h-7 rounded-full bg-amber-500 text-white text-sm font-bold flex items-center justify-center flex-shrink-0">
                {item.step}
              </span>
              <div>
                <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100">{item.title}</p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5 leading-relaxed">{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
