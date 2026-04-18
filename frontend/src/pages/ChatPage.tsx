/**
 * ChatPage — Streaming chat with AI agents.
 * Covers AC-005: Hierarquia de Agentes (chat execution).
 */

import { useEffect, useState, useRef } from 'react'
import api from '../lib/api'
import { Send, Bot, User, Loader2, Network } from 'lucide-react'

interface Message {
  role: 'user' | 'assistant' | 'system'
  content: string
  agent?: string
}

interface Agent {
  id: string
  name: string
  model: string
}

export function ChatPage() {
  const [agents, setAgents] = useState<Agent[]>([])
  const [selectedAgent, setSelectedAgent] = useState('')
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.get('/agents').then(({ data }) => {
      setAgents(data.agents)
      if (data.agents.length > 0) setSelectedAgent(data.agents[0].id)
    })
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || !selectedAgent || isStreaming) return

    const userMsg: Message = { role: 'user', content: input }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsStreaming(true)

    try {
      const token = localStorage.getItem('access_token')
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ message: input, agent_id: selectedAgent }),
      })

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      let assistantContent = ''
      let currentAgent = ''

      while (reader) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const data = line.slice(6)
          if (data === '[DONE]') break

          try {
            const event = JSON.parse(data)
            if (event.type === 'agent_start') {
              currentAgent = event.agent
            } else if (event.type === 'agent_delegate') {
              setMessages(prev => [...prev, {
                role: 'system',
                content: `🔀 Delegating from ${event.from} → ${event.to}`,
              }])
            } else if (event.type === 'token') {
              assistantContent += event.content
              setMessages(prev => {
                const updated = [...prev]
                const lastIdx = updated.length - 1
                if (lastIdx >= 0 && updated[lastIdx].role === 'assistant') {
                  updated[lastIdx] = { ...updated[lastIdx], content: assistantContent }
                } else {
                  updated.push({ role: 'assistant', content: assistantContent, agent: currentAgent })
                }
                return updated
              })
            }
          } catch { /* skip parse errors */ }
        }
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'system', content: '⚠️ Error connecting to agent.' }])
    }

    setIsStreaming(false)
  }

  const agent = agents.find(a => a.id === selectedAgent)

  return (
    <div className="flex flex-col h-[calc(100vh-3rem)]">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">Chat</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">Talk to your AI agents</p>
        </div>
        <select value={selectedAgent} onChange={(e) => setSelectedAgent(e.target.value)}
          className="bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 outline-none">
          {agents.map(a => <option key={a.id} value={a.id}>{a.name} ({a.model})</option>)}
        </select>
      </div>

      {/* Messages */}
      <div className="flex-1 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-zinc-400 py-12">
            <Bot size={48} className="mb-4 opacity-30" />
            <p className="text-sm">Start a conversation with <strong>{agent?.name || 'an agent'}</strong></p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
            {msg.role !== 'user' && (
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
                msg.role === 'system' ? 'bg-zinc-100 dark:bg-zinc-800' : 'bg-gradient-to-br from-amber-500 to-amber-600'
              }`}>
                {msg.role === 'system' ? <Network size={14} className="text-zinc-500" /> : <Bot size={14} className="text-white" />}
              </div>
            )}
            <div className={`max-w-[75%] rounded-lg px-4 py-3 text-sm leading-relaxed ${
              msg.role === 'user'
                ? 'bg-slate-500 text-white'
                : msg.role === 'system'
                ? 'bg-zinc-50 dark:bg-zinc-800 text-zinc-500 text-xs italic'
                : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100'
            }`}>
              {msg.agent && msg.role === 'assistant' && (
                <p className="text-[10px] uppercase tracking-wider text-amber-500 mb-1 font-medium">{msg.agent}</p>
              )}
              <p className="whitespace-pre-wrap">{msg.content}</p>
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-slate-400 to-slate-600 flex items-center justify-center flex-shrink-0">
                <User size={14} className="text-white" />
              </div>
            )}
          </div>
        ))}
        {isStreaming && (
          <div className="flex gap-2 items-center text-zinc-400 text-sm">
            <Loader2 size={14} className="animate-spin" /> Thinking...
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="mt-4 flex gap-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
          placeholder="Type your message..."
          disabled={isStreaming || !selectedAgent}
          className="flex-1 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-4 py-3 text-sm focus:ring-2 focus:ring-slate-500 outline-none disabled:opacity-50"
        />
        <button onClick={handleSend} disabled={isStreaming || !input.trim()}
          className="bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-5 py-3 font-medium text-sm flex items-center gap-2 disabled:opacity-50 transition-colors">
          <Send size={16} />
        </button>
      </div>
    </div>
  )
}
