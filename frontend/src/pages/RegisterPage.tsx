/**
 * RegisterPage — AC-001: User registration with tenant creation.
 */

import { useState, FormEvent } from 'react'
import { useAuthStore } from '../stores/authStore'
import { UserPlus } from 'lucide-react'

interface Props {
  onNavigate: (path: string) => void
}

export function RegisterPage({ onNavigate }: Props) {
  const { register, isLoading } = useAuthStore()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [tenantName, setTenantName] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await register(name, email, password, tenantName)
      onNavigate('/dashboard')
    } catch (err: any) {
      setError(err.message)
    }
  }

  return (
    <div className="min-h-screen bg-zinc-100 dark:bg-zinc-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex w-16 h-16 rounded-2xl bg-gradient-to-br from-slate-500 to-amber-500 items-center justify-center text-white text-2xl font-bold mb-4 shadow-lg">
            S
          </div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">Create Account</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">Start building with ScaffoldAi</p>
        </div>

        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md p-6">
          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 text-sm text-red-700 dark:text-red-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 block mb-1.5">Name</label>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} required minLength={2}
                className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none"
                placeholder="Your name" />
            </div>

            <div>
              <label className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 block mb-1.5">Email</label>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required
                className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none"
                placeholder="you@company.com" />
            </div>

            <div>
              <label className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 block mb-1.5">Password</label>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8}
                className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none"
                placeholder="Min. 8 characters" />
            </div>

            <div>
              <label className="text-[10px] uppercase tracking-wider text-zinc-400 dark:text-zinc-500 block mb-1.5">Organization (optional)</label>
              <input type="text" value={tenantName} onChange={(e) => setTenantName(e.target.value)}
                className="w-full bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none"
                placeholder="Your company or team name" />
            </div>

            <button type="submit" disabled={isLoading}
              className="w-full bg-slate-500 hover:bg-slate-600 text-white rounded-lg px-4 py-2.5 font-medium text-sm transition-colors flex items-center justify-center gap-2 disabled:opacity-50">
              {isLoading ? (
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <><UserPlus size={16} /> Create Account</>
              )}
            </button>
          </form>
        </div>

        <p className="text-center mt-6 text-sm text-zinc-500 dark:text-zinc-400">
          Already have an account?{' '}
          <button onClick={() => onNavigate('/login')} className="text-slate-500 dark:text-slate-400 underline hover:text-slate-600 font-medium">
            Sign in
          </button>
        </p>
      </div>
    </div>
  )
}
