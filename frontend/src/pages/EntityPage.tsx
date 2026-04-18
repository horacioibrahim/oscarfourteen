/**
 * EntityPage — Dynamic CRUD interface generated from JSON-Schema.
 * Covers AC-003: CRUD Dinamico via JSON-Schema.
 */

import { useEffect, useState, useCallback } from 'react'
import api from '../lib/api'
import { Plus, Search, ChevronLeft, ChevronRight, Pencil, Trash2, X } from 'lucide-react'

interface Props {
  entityName: string
}

export function EntityPage({ entityName }: Props) {
  const [records, setRecords] = useState<any[]>([])
  const [schema, setSchema] = useState<any>(null)
  const [columns, setColumns] = useState<string[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editId, setEditId] = useState<string | null>(null)
  const [formData, setFormData] = useState<Record<string, any>>({})
  const [error, setError] = useState('')

  const limit = 20

  const load = useCallback(async () => {
    setIsLoading(true)
    try {
      const { data } = await api.get(`/dynamic/${entityName}`, {
        params: { page, limit, search: search || undefined },
      })
      setRecords(data.items)
      setTotal(data.total)
      setSchema(data.schema)
      setColumns(data.table_columns || Object.keys(data.schema?.properties || {}).slice(0, 5))
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load')
    }
    setIsLoading(false)
  }, [entityName, page, search])

  useEffect(() => { load() }, [load])

  const handleSave = async () => {
    setError('')
    try {
      if (editId) {
        await api.put(`/dynamic/${entityName}/${editId}`, formData)
      } else {
        await api.post(`/dynamic/${entityName}`, formData)
      }
      setShowForm(false)
      setEditId(null)
      setFormData({})
      load()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Validation error')
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this record?')) return
    await api.delete(`/dynamic/${entityName}/${id}`)
    load()
  }

  const openEdit = (record: any) => {
    const data = { ...record }
    delete data.id
    delete data.tenant_id
    delete data.created_at
    delete data.updated_at
    delete data.created_by
    delete data.updated_by
    delete data.deleted_at
    setFormData(data)
    setEditId(record.id)
    setShowForm(true)
  }

  const totalPages = Math.ceil(total / limit)
  const properties = schema?.properties || {}

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight capitalize">{entityName.replace(/_/g, ' ')}</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">{total} records</p>
        </div>
        <button
          onClick={() => { setShowForm(true); setEditId(null); setFormData({}) }}
          className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2 transition-colors"
        >
          <Plus size={16} /> New Record
        </button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
        <input
          type="text"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          placeholder="Search..."
          className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg pl-10 pr-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none"
        />
      </div>

      {/* Table */}
      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center text-zinc-400">
            <div className="w-8 h-8 border-2 border-zinc-300 border-t-slate-500 rounded-full animate-spin mx-auto" />
          </div>
        ) : records.length === 0 ? (
          <div className="p-12 text-center text-zinc-400 text-sm">No records found</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-zinc-200 dark:border-zinc-800">
                {columns.map((col) => (
                  <th key={col} className="text-left px-4 py-3 text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 font-medium">
                    {properties[col]?.title || col}
                  </th>
                ))}
                <th className="px-4 py-3 w-24" />
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={record.id} className="border-b border-zinc-100 dark:border-zinc-800/50 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 transition-colors">
                  {columns.map((col) => (
                    <td key={col} className="px-4 py-3 text-zinc-900 dark:text-zinc-100">
                      {typeof record[col] === 'object' ? JSON.stringify(record[col]) : String(record[col] ?? '')}
                    </td>
                  ))}
                  <td className="px-4 py-3 flex items-center gap-1">
                    <button onClick={() => openEdit(record)} className="p-1.5 rounded text-zinc-400 hover:text-slate-500 hover:bg-slate-50">
                      <Pencil size={14} />
                    </button>
                    <button onClick={() => handleDelete(record.id)} className="p-1.5 rounded text-zinc-400 hover:text-red-500 hover:bg-red-50">
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-zinc-200 dark:border-zinc-800">
            <p className="text-xs text-zinc-400">Page {page} of {totalPages}</p>
            <div className="flex gap-1">
              <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                className="p-1.5 rounded border border-zinc-300 dark:border-zinc-700 text-zinc-600 hover:bg-zinc-50 disabled:opacity-30">
                <ChevronLeft size={14} />
              </button>
              <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}
                className="p-1.5 rounded border border-zinc-300 dark:border-zinc-700 text-zinc-600 hover:bg-zinc-50 disabled:opacity-30">
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Form Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm">
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-xl w-full max-w-lg max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800">
              <h3 className="text-base font-semibold text-zinc-950 dark:text-zinc-50">
                {editId ? 'Edit Record' : 'New Record'}
              </h3>
              <button onClick={() => setShowForm(false)} className="p-1 rounded hover:bg-zinc-100 dark:hover:bg-zinc-800">
                <X size={18} className="text-zinc-400" />
              </button>
            </div>
            <div className="p-6 space-y-4">
              {error && (
                <div className="p-3 rounded-lg bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 text-sm text-red-700 dark:text-red-300">{error}</div>
              )}
              {Object.entries(properties).map(([key, prop]: [string, any]) => (
                <div key={key}>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 block mb-1.5">
                    {prop.title || key}
                    {schema?.required?.includes(key) && <span className="text-red-500 ml-0.5">*</span>}
                  </label>
                  {prop.enum ? (
                    <select
                      value={formData[key] || ''}
                      onChange={(e) => setFormData({ ...formData, [key]: e.target.value })}
                      className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                    >
                      <option value="">Select...</option>
                      {prop.enum.map((opt: string) => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                  ) : prop.type === 'number' || prop.type === 'integer' ? (
                    <input
                      type="number"
                      value={formData[key] ?? ''}
                      onChange={(e) => setFormData({ ...formData, [key]: prop.type === 'integer' ? parseInt(e.target.value) : parseFloat(e.target.value) })}
                      className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                    />
                  ) : (
                    <input
                      type="text"
                      value={formData[key] || ''}
                      onChange={(e) => setFormData({ ...formData, [key]: e.target.value })}
                      className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                    />
                  )}
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-3 px-6 py-4 border-t border-zinc-200 dark:border-zinc-800">
              <button onClick={() => setShowForm(false)} className="border border-zinc-300 text-zinc-600 hover:bg-zinc-50 rounded-lg px-4 py-2 font-medium text-sm">
                Cancel
              </button>
              <button onClick={handleSave} className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm">
                {editId ? 'Update' : 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
