/**
 * SchemaAdminPage — Create and manage dynamic entity schemas.
 * Covers AC-003: Schema Registry (JSON-Schema definition).
 */

import { useEffect, useState } from 'react'
import api from '../lib/api'
import { Plus, Database, Trash2, Pencil, X, Save, Code } from 'lucide-react'

interface Schema {
  id: string
  name: string
  display_name: string
  icon: string
  schema: any
  table_columns: string[]
  searchable_fields: string[]
}

export function SchemaAdminPage() {
  const [schemas, setSchemas] = useState<Schema[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editSchema, setEditSchema] = useState<Schema | null>(null)
  const [form, setForm] = useState({ name: '', display_name: '', icon: 'Database', schemaJson: '{\n  "type": "object",\n  "required": [],\n  "properties": {}\n}' })
  const [error, setError] = useState('')

  const load = async () => {
    setIsLoading(true)
    try {
      const { data } = await api.get('/schemas')
      setSchemas(data.schemas)
    } catch { /* ignore */ }
    setIsLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleSave = async () => {
    setError('')
    try {
      const schemaDef = JSON.parse(form.schemaJson)
      const payload = {
        name: form.name,
        display_name: form.display_name,
        icon: form.icon,
        schema: schemaDef,
      }
      if (editSchema) {
        await api.put(`/schemas/${editSchema.name}`, { display_name: form.display_name, icon: form.icon, schema: schemaDef })
      } else {
        await api.post('/schemas', payload)
      }
      setShowForm(false)
      setEditSchema(null)
      load()
    } catch (err: any) {
      if (err instanceof SyntaxError) {
        setError('Invalid JSON syntax')
      } else {
        setError(err.response?.data?.detail || 'Error saving schema')
      }
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">Schema Registry</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">Define dynamic entities via JSON-Schema</p>
        </div>
        <button onClick={() => { setShowForm(true); setEditSchema(null); setForm({ name: '', display_name: '', icon: 'Database', schemaJson: '{\n  "type": "object",\n  "required": [],\n  "properties": {\n    "name": { "type": "string", "title": "Name" }\n  }\n}' }) }}
          className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2">
          <Plus size={16} /> New Schema
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-12"><div className="w-8 h-8 border-2 border-zinc-300 border-t-slate-500 rounded-full animate-spin mx-auto" /></div>
      ) : schemas.length === 0 ? (
        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-12 text-center text-zinc-400 text-sm">
          No schemas defined. Create your first entity schema.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {schemas.map((s) => (
            <div key={s.id} className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-slate-500 to-slate-600 flex items-center justify-center text-white">
                    <Database size={18} />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-zinc-950 dark:text-zinc-50">{s.display_name}</h3>
                    <code className="text-[10px] text-zinc-400 font-mono">{s.name}</code>
                  </div>
                </div>
                <button onClick={() => { setEditSchema(s); setForm({ name: s.name, display_name: s.display_name, icon: s.icon, schemaJson: JSON.stringify(s.schema, null, 2) }); setShowForm(true) }}
                  className="p-1.5 rounded text-zinc-400 hover:text-slate-500 hover:bg-slate-50"><Pencil size={14} /></button>
              </div>
              <div className="space-y-1.5 text-xs text-zinc-500">
                <p><strong>{Object.keys(s.schema?.properties || {}).length}</strong> fields</p>
                {s.table_columns.length > 0 && <p>Columns: {s.table_columns.join(', ')}</p>}
              </div>
            </div>
          ))}
        </div>
      )}

      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm">
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-xl w-full max-w-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800">
              <h3 className="text-base font-semibold text-zinc-950 dark:text-zinc-50 flex items-center gap-2">
                <Code size={16} className="text-slate-500" />
                {editSchema ? 'Edit Schema' : 'New Schema'}
              </h3>
              <button onClick={() => setShowForm(false)} className="p-1 rounded hover:bg-zinc-100"><X size={18} className="text-zinc-400" /></button>
            </div>
            <div className="p-6 space-y-4">
              {error && <div className="p-3 rounded-lg bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 text-sm text-red-700">{error}</div>}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Name (slug) <span className="text-red-500">*</span></label>
                  <input type="text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} disabled={!!editSchema}
                    className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none disabled:opacity-50 font-mono"
                    placeholder="processo_judicial" />
                </div>
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Display Name <span className="text-red-500">*</span></label>
                  <input type="text" value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                    className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                    placeholder="Processo Judicial" />
                </div>
              </div>
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">JSON-Schema <span className="text-red-500">*</span></label>
                <textarea value={form.schemaJson} onChange={(e) => setForm({ ...form, schemaJson: e.target.value })} rows={14}
                  className="w-full bg-zinc-950 text-emerald-400 border border-zinc-700 rounded-lg px-4 py-3 text-sm font-mono focus:ring-2 focus:ring-slate-500 outline-none resize-none"
                  spellCheck={false} />
              </div>
            </div>
            <div className="flex justify-end gap-3 px-6 py-4 border-t border-zinc-200 dark:border-zinc-800">
              <button onClick={() => setShowForm(false)} className="border border-zinc-300 text-zinc-600 hover:bg-zinc-50 rounded-lg px-4 py-2 font-medium text-sm">Cancel</button>
              <button onClick={handleSave} className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2"><Save size={14} /> Save Schema</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
