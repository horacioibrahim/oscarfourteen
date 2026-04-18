/**
 * AgentsPage — AI Agent management interface.
 * Covers AC-004: Configuracao de Agentes AI via Interface Web.
 * Covers AC-005: Hierarquia de Agentes (Supervisor Pattern).
 */

import { useEffect, useState } from 'react'
import api from '../lib/api'
import { Plus, Bot, Network, Trash2, Pencil, X, ChevronRight } from 'lucide-react'

interface Agent {
  id: string
  name: string
  model: string
  system_prompt: string
  temperature: number
  max_tokens: number
  skills: string[]
  supervisor_id: string | null
  workers?: Agent[]
}

export function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editAgent, setEditAgent] = useState<Agent | null>(null)
  const [form, setForm] = useState({
    name: '', model: 'gpt-4o-mini', system_prompt: '', temperature: 0.7,
    max_tokens: 4096, skills: '', supervisor_id: '',
  })

  const load = async () => {
    setIsLoading(true)
    try {
      const { data } = await api.get('/agents')
      setAgents(data.agents)
    } catch { /* ignore */ }
    setIsLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleSave = async () => {
    const payload = {
      ...form,
      skills: form.skills ? form.skills.split(',').map(s => s.trim()) : [],
      supervisor_id: form.supervisor_id || null,
    }
    try {
      if (editAgent) {
        await api.put(`/agents/${editAgent.id}`, payload)
      } else {
        await api.post('/agents', payload)
      }
      setShowForm(false)
      setEditAgent(null)
      load()
    } catch { /* ignore */ }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this agent?')) return
    await api.delete(`/agents/${id}`)
    load()
  }

  const openEdit = (agent: Agent) => {
    setForm({
      name: agent.name,
      model: agent.model,
      system_prompt: agent.system_prompt,
      temperature: agent.temperature,
      max_tokens: agent.max_tokens,
      skills: agent.skills.join(', '),
      supervisor_id: agent.supervisor_id || '',
    })
    setEditAgent(agent)
    setShowForm(true)
  }

  const supervisors = agents.filter(a => !a.supervisor_id)
  const workers = agents.filter(a => a.supervisor_id)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">AI Agents</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">{agents.length} agents configured</p>
        </div>
        <button onClick={() => { setShowForm(true); setEditAgent(null); setForm({ name: '', model: 'gpt-4o-mini', system_prompt: '', temperature: 0.7, max_tokens: 4096, skills: '', supervisor_id: '' }) }}
          className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm flex items-center gap-2">
          <Plus size={16} /> New Agent
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-12"><div className="w-8 h-8 border-2 border-zinc-300 border-t-slate-500 rounded-full animate-spin mx-auto" /></div>
      ) : agents.length === 0 ? (
        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-12 text-center text-zinc-400 text-sm">
          No agents yet. Create your first AI agent.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {agents.map((agent) => {
            const agentWorkers = workers.filter(w => w.supervisor_id === agent.id)
            const supervisor = supervisors.find(s => s.id === agent.supervisor_id)
            return (
              <div key={agent.id} className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center text-white ${
                      agent.supervisor_id ? 'bg-gradient-to-br from-emerald-500 to-emerald-600' : 'bg-gradient-to-br from-amber-500 to-amber-600'
                    }`}>
                      {agent.supervisor_id ? <Bot size={20} /> : <Network size={20} />}
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-zinc-950 dark:text-zinc-50">{agent.name}</h3>
                      <p className="text-[10px] uppercase tracking-wider text-zinc-400">
                        {agent.supervisor_id ? 'Worker' : agentWorkers.length > 0 ? 'Supervisor' : 'Standalone'}
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-1">
                    <button onClick={() => openEdit(agent)} className="p-1.5 rounded text-zinc-400 hover:text-slate-500 hover:bg-slate-50"><Pencil size={14} /></button>
                    <button onClick={() => handleDelete(agent.id)} className="p-1.5 rounded text-zinc-400 hover:text-red-500 hover:bg-red-50"><Trash2 size={14} /></button>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Model</span>
                    <span className="font-medium text-zinc-600 dark:text-zinc-300 bg-zinc-100 dark:bg-zinc-800 px-2 py-0.5 rounded-full">{agent.model}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Temperature</span>
                    <span className="text-zinc-600 dark:text-zinc-300">{agent.temperature}</span>
                  </div>
                  {agent.skills.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      {agent.skills.map(s => (
                        <span key={s} className="px-2 py-0.5 bg-amber-50 dark:bg-amber-950 text-amber-600 dark:text-amber-400 rounded-full text-[10px] font-medium">{s}</span>
                      ))}
                    </div>
                  )}
                  {supervisor && (
                    <div className="flex items-center gap-1 mt-2 text-zinc-400">
                      <ChevronRight size={12} />
                      <span>Reports to: <strong className="text-zinc-600 dark:text-zinc-300">{supervisor.name}</strong></span>
                    </div>
                  )}
                  {agentWorkers.length > 0 && (
                    <div className="mt-2 border-t border-zinc-100 dark:border-zinc-800 pt-2">
                      <span className="text-zinc-400">Workers: </span>
                      {agentWorkers.map(w => <span key={w.id} className="text-zinc-600 dark:text-zinc-300">{w.name}{', '}</span>)}
                    </div>
                  )}
                </div>

                <p className="mt-3 text-xs text-zinc-500 dark:text-zinc-400 line-clamp-2 italic">{agent.system_prompt}</p>
              </div>
            )
          })}
        </div>
      )}

      {/* Form Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm">
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-xl w-full max-w-lg max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800">
              <h3 className="text-base font-semibold text-zinc-950 dark:text-zinc-50">{editAgent ? 'Edit Agent' : 'New Agent'}</h3>
              <button onClick={() => setShowForm(false)} className="p-1 rounded hover:bg-zinc-100 dark:hover:bg-zinc-800"><X size={18} className="text-zinc-400" /></button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Name <span className="text-red-500">*</span></label>
                <input type="text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none" placeholder="e.g. Analista Junior" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Model</label>
                  <select value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })}
                    className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none">
                    <option value="gpt-4o-mini">GPT-4o Mini</option>
                    <option value="gpt-4o">GPT-4o</option>
                    <option value="claude-3-5-sonnet-20241022">Claude 3.5 Sonnet</option>
                    <option value="claude-3-5-haiku-20241022">Claude 3.5 Haiku</option>
                    <option value="gemini/gemini-2.0-flash">Gemini 2.0 Flash</option>
                  </select>
                </div>
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Temperature</label>
                  <input type="number" min="0" max="2" step="0.1" value={form.temperature}
                    onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
                    className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none" />
                </div>
              </div>
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">System Prompt</label>
                <textarea value={form.system_prompt} onChange={(e) => setForm({ ...form, system_prompt: e.target.value })} rows={4}
                  className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none resize-none"
                  placeholder="You are a helpful..." />
              </div>
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Skills (comma-separated)</label>
                <input type="text" value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })}
                  className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none"
                  placeholder="document_search, summarize, code_review" />
              </div>
              <div>
                <label className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1.5">Supervisor</label>
                <select value={form.supervisor_id} onChange={(e) => setForm({ ...form, supervisor_id: e.target.value })}
                  className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none">
                  <option value="">None (standalone/supervisor)</option>
                  {agents.filter(a => a.id !== editAgent?.id).map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-3 px-6 py-4 border-t border-zinc-200 dark:border-zinc-800">
              <button onClick={() => setShowForm(false)} className="border border-zinc-300 text-zinc-600 hover:bg-zinc-50 rounded-lg px-4 py-2 font-medium text-sm">Cancel</button>
              <button onClick={handleSave} className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2 font-medium text-sm">
                {editAgent ? 'Update' : 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
