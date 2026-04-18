/**
 * MenuAdminPage — Manage dynamic menu items.
 * Covers AC-002: Menu Dinamico via Banco de Dados.
 */

import { useEffect, useState } from 'react'
import api from '../lib/api'
import { Plus, GripVertical, Pencil, Trash2, X, Save } from 'lucide-react'

interface MenuItem {
  id: string
  label: string
  icon: string
  route: string
  order: number
}

export function MenuAdminPage() {
  const [items, setItems] = useState<MenuItem[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editItem, setEditItem] = useState<MenuItem | null>(null)
  const [form, setForm] = useState({ label: '', icon: 'Circle', route: '', order: 0 })

  const load = async () => {
    setIsLoading(true)
    try {
      const { data } = await api.get('/menus')
      setItems(data.items)
    } catch { /* ignore */ }
    setIsLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleSave = async () => {
    try {
      if (editItem) {
        await api.put(`/menus/${editItem.id}`, form)
      } else {
        await api.post('/menus', form)
      }
      setShowForm(false)
      setEditItem(null)
      load()
    } catch { /* ignore */ }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this menu item?')) return
    await api.delete(`/menus/${id}`)
    load()
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">Menu Administration</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">Manage sidebar navigation items</p>
        </div>
        <button onClick={() => { setShowForm(true); setEditItem(null); setForm({ label: '', icon: 'Circle', route: '', order: items.length }) }}
          className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2">
          <Plus size={16} /> Add Menu Item
        </button>
      </div>

      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center"><div className="w-8 h-8 border-2 border-zinc-300 border-t-slate-500 rounded-full animate-spin mx-auto" /></div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center text-zinc-400 text-sm">No custom menu items.</div>
        ) : (
          <div className="divide-y divide-zinc-100 dark:divide-zinc-800">
            {items.map((item) => (
              <div key={item.id} className="flex items-center gap-4 px-6 py-3 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 transition-colors">
                <GripVertical size={14} className="text-zinc-300 cursor-grab" />
                <div className="flex-1">
                  <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100">{item.label}</p>
                  <p className="text-xs text-zinc-400">{item.route} · icon: {item.icon}</p>
                </div>
                <span className="text-xs text-zinc-400">#{item.order}</span>
                <button onClick={() => { setEditItem(item); setForm(item); setShowForm(true) }} className="p-1.5 rounded text-zinc-400 hover:text-slate-500 hover:bg-slate-50"><Pencil size={14} /></button>
                <button onClick={() => handleDelete(item.id)} className="p-1.5 rounded text-zinc-400 hover:text-red-500 hover:bg-red-50"><Trash2 size={14} /></button>
              </div>
            ))}
          </div>
        )}
      </div>

      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm">
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-xl w-full max-w-md">
            <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800">
              <h3 className="text-base font-semibold text-zinc-950 dark:text-zinc-50">{editItem ? 'Edit' : 'New'} Menu Item</h3>
              <button onClick={() => setShowForm(false)} className="p-1 rounded hover:bg-zinc-100"><X size={18} className="text-zinc-400" /></button>
            </div>
            <div className="p-6 space-y-4">
              {[
                { key: 'label', label: 'Label', placeholder: 'Dashboard' },
                { key: 'icon', label: 'Icon', placeholder: 'LayoutDashboard' },
                { key: 'route', label: 'Route', placeholder: '/dashboard' },
              ].map(({ key, label, placeholder }) => (
                <div key={key}>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">{label}</label>
                  <input type="text" value={(form as any)[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                    className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                    placeholder={placeholder} />
                </div>
              ))}
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Order</label>
                <input type="number" value={form.order} onChange={(e) => setForm({ ...form, order: parseInt(e.target.value) })}
                  className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none" />
              </div>
            </div>
            <div className="flex justify-end gap-3 px-6 py-4 border-t border-zinc-200 dark:border-zinc-800">
              <button onClick={() => setShowForm(false)} className="border border-zinc-300 text-zinc-600 hover:bg-zinc-50 rounded-lg px-4 py-2 font-medium text-sm">Cancel</button>
              <button onClick={handleSave} className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2"><Save size={14} /> Save</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
