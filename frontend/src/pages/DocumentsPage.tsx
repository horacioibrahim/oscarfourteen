/**
 * DocumentsPage — Document upload and management for RAG.
 * Covers AC-006: Pipeline RAG Funcional.
 */

import { useEffect, useState, useRef } from 'react'
import api from '../lib/api'
import { Upload, FileText, Trash2, Check, AlertCircle, Clock, Loader2 } from 'lucide-react'

interface Doc {
  id: string
  filename: string
  file_size: number
  status: string
  chunk_count: number
  created_at: string
}

const STATUS_MAP: Record<string, { icon: any; color: string; label: string }> = {
  uploaded: { icon: Clock, color: 'text-zinc-400', label: 'Uploaded' },
  pending_processing: { icon: Clock, color: 'text-amber-500', label: 'Pending' },
  processing: { icon: Loader2, color: 'text-blue-500 animate-spin', label: 'Processing' },
  indexed: { icon: Check, color: 'text-emerald-500', label: 'Indexed' },
  error: { icon: AlertCircle, color: 'text-red-500', label: 'Error' },
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1048576).toFixed(1)} MB`
}

export function DocumentsPage() {
  const [docs, setDocs] = useState<Doc[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  const load = async () => {
    setIsLoading(true)
    try {
      const { data } = await api.get('/documents')
      setDocs(data.items)
    } catch { /* ignore */ }
    setIsLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleUpload = async (files: FileList | null) => {
    if (!files) return
    setIsUploading(true)
    for (const file of Array.from(files)) {
      const formData = new FormData()
      formData.append('file', file)
      try {
        await api.post('/documents/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      } catch { /* ignore */ }
    }
    setIsUploading(false)
    load()
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this document?')) return
    await api.delete(`/documents/${id}`)
    load()
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-zinc-950 dark:text-zinc-50 tracking-tight">Documents</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">Upload documents for RAG indexing</p>
        </div>
      </div>

      {/* Drop zone */}
      <div
        onClick={() => fileRef.current?.click()}
        className="border-2 border-dashed border-zinc-300 dark:border-zinc-700 rounded-lg p-8 text-center cursor-pointer hover:border-slate-500 hover:bg-slate-50/50 dark:hover:bg-slate-950/30 transition-all"
      >
        <input ref={fileRef} type="file" className="hidden" multiple accept=".pdf,.docx,.txt,.md,.csv"
          onChange={(e) => handleUpload(e.target.files)} />
        {isUploading ? (
          <Loader2 size={32} className="mx-auto mb-3 text-slate-500 animate-spin" />
        ) : (
          <Upload size={32} className="mx-auto mb-3 text-zinc-400" />
        )}
        <p className="text-sm font-medium text-zinc-600 dark:text-zinc-300">
          {isUploading ? 'Uploading...' : 'Click or drop files here'}
        </p>
        <p className="text-xs text-zinc-400 mt-1">PDF, DOCX, TXT, MD, CSV — up to 50MB</p>
      </div>

      {/* Document list */}
      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-md overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center"><div className="w-8 h-8 border-2 border-zinc-300 border-t-slate-500 rounded-full animate-spin mx-auto" /></div>
        ) : docs.length === 0 ? (
          <div className="p-12 text-center text-zinc-400 text-sm">No documents uploaded yet.</div>
        ) : (
          <div className="divide-y divide-zinc-100 dark:divide-zinc-800">
            {docs.map((doc) => {
              const status = STATUS_MAP[doc.status] || STATUS_MAP.uploaded
              const StatusIcon = status.icon
              return (
                <div key={doc.id} className="flex items-center gap-4 px-6 py-4 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 transition-colors">
                  <div className="w-10 h-10 rounded-lg bg-zinc-100 dark:bg-zinc-800 flex items-center justify-center">
                    <FileText size={18} className="text-zinc-500" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100 truncate">{doc.filename}</p>
                    <p className="text-xs text-zinc-400 mt-0.5">{formatSize(doc.file_size)} · {doc.chunk_count} chunks</p>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <StatusIcon size={14} className={status.color} />
                    <span className="text-zinc-500">{status.label}</span>
                  </div>
                  <button onClick={() => handleDelete(doc.id)} className="p-1.5 rounded text-zinc-400 hover:text-red-500 hover:bg-red-50">
                    <Trash2 size={14} />
                  </button>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
