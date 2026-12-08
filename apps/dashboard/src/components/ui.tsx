'use client'

import { ReactNode, useState, useEffect, FormEvent, ChangeEvent } from 'react'
import { apiFetch } from '@/lib/auth'
import { cn } from '@/lib/utils'
import { ChevronRight, ChevronLeft, Menu, X, Key, BarChart3, Play, CreditCard, Settings, LogOut, Plus, Copy, Trash2, Eye, EyeOff } from 'lucide-react'

// Simple components using JSX
function Button({ className = "", children, ...props }: any) {
  return <button className={cn("inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed", className)} {...props}>{children}</button>
}
Button.secondary = function({ className = "", children, ...props }: any) {
  return <button className={cn("inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2", className)} {...props}>{children}</button>
}

function Input({ className = "", ...props }: any) {
  return <input className={cn("w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent", className)} {...props} />
}

function Textarea({ className = "", ...props }: any) {
  return <textarea className={cn("w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent", className)} {...props} />
}

function Select({ className = "", children, ...props }: any) {
  return <select className={cn("w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent", className)} {...props}>{children}</select>
}

// Layout Components
export function Layout({ children, sidebarOpen, onSidebarToggle }: { children: React.ReactNode; sidebarOpen: boolean; onSidebarToggle: () => void }) {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-dark-bg">
      <div className={"transition-all duration-300 " + (sidebarOpen ? "lg:pl-64" : "lg:pl-16")}>
        <main className="p-6 min-h-[calc(100vh-4rem)]">{children}</main>
        <footer className="px-6 pb-6 text-center text-xs text-gray-400 dark:text-gray-500">
          Quantum Gateway &middot; Dashboard
        </footer>
      </div>
    </div>
  )
}

export function Sidebar({ open, activeTab, onTabChange, onClose, onSignOut }: { open: boolean; activeTab: string; onTabChange: (tab: string) => void; onClose?: () => void; onSignOut?: () => void }) {
  // On small screens a nav tap closes the off-canvas sidebar; on desktop
  // it stays put.
  const go = (tab: string) => {
    onTabChange(tab)
    if (typeof window !== 'undefined' && window.innerWidth < 1024) onClose?.()
  }
  const itemClass = (tab: string) =>
    "w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors " +
    (activeTab === tab
      ? "bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400"
      : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white")

  return (
    <>
      {open && (
        <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={onClose} aria-hidden="true" />
      )}
    <aside className={"fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-dark-card border-r border-gray-200 dark:border-dark-border transition-transform duration-300" + (open ? " translate-x-0" : " -translate-x-full lg:translate-x-0") + (!open ? " lg:w-16" : "")}>
      <div className="flex h-16 items-center justify-between px-4 border-b border-gray-200 dark:border-dark-border">
        <h1 className="text-xl font-bold text-primary-600 dark:text-primary-400">Quantum Gateway</h1>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1" aria-label="Main navigation">
        <button className={itemClass('overview')} onClick={() => go('overview')}>
          <BarChart3 className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Overview</span>
        </button>
        <button className={itemClass('keys')} onClick={() => go('keys')}>
          <Key className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>API Keys</span>
        </button>
        <button className={itemClass('usage')} onClick={() => go('usage')}>
          <BarChart3 className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Usage</span>
        </button>
        <button className={itemClass('playground')} onClick={() => go('playground')}>
          <Play className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Playground</span>
        </button>
        <button className={itemClass('billing')} onClick={() => go('billing')}>
          <CreditCard className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Billing</span>
        </button>
      </nav>
      <div className="p-3 border-t border-gray-200 dark:border-dark-border">
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800">
          <Settings className="h-5 w-5" />
          <span>Settings</span>
        </button>
        <button onClick={onSignOut} className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20">
          <LogOut className="h-5 w-5" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
    </>
  )
}

export function Header({ onMenuClick, userEmail }: { onMenuClick: () => void; userEmail?: string }) {
  const initials = (userEmail || 'QG').split('@')[0].slice(0, 2).toUpperCase()
  return (
    <header className="sticky top-0 z-40 h-16 bg-white/80 dark:bg-dark-card/80 backdrop-blur-sm border-b border-gray-200 dark:border-dark-border">
      <div className="flex h-full items-center justify-between px-4 sm:px-6">
        <button onClick={onMenuClick} className="lg:hidden p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800" aria-label="Toggle sidebar">
          <Menu className="h-6 w-6" />
        </button>
        <div className="flex-1 lg:flex-none" />
        <div className="flex items-center gap-4">
          <div className="hidden sm:block w-64">
            <div className="relative">
              <input type="search" placeholder="Search..." className="w-full pl-10 pr-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 border-0 rounded-full text-gray-900 dark:text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500" />
              <svg className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button className="p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800" aria-label="Notifications">
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
              </svg>
            </button>
            <div className="flex items-center gap-3">
              {userEmail && (
                <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-gray-800">
                  <div className="w-2 h-2 rounded-full bg-green-500" />
                  <span className="text-xs font-medium text-gray-700 dark:text-gray-300">{userEmail}</span>
                </div>
              )}
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white" aria-label="User menu" title={userEmail || 'Signed in'}>
                {initials}
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}

export function Content({ children }: { children: React.ReactNode }) {
  return <div className="max-w-7xl mx-auto">{children}</div>
}

export function Card({ title, children, className = "" }: { title?: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={"bg-white dark:bg-dark-card rounded-xl border border-gray-200 dark:border-dark-border shadow-sm " + className}>
      {title && (
        <div className="px-6 py-4 border-b border-gray-200 dark:border-dark-border">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{title}</h3>
        </div>
      )}
      <div className="p-6">{children}</div>
    </div>
  )
}

export function StatCard({ title, value, change, trend, good, sub }: { title: string; value: string; change?: string; trend?: 'up' | 'down'; good?: boolean; sub?: string }) {
  // Colour means good/bad, not up/down: a falling latency or error rate
  // is an improvement (green). Pass `good` explicitly where the direction
  // is known; otherwise up is treated as good.
  const isGood = good !== undefined ? good : trend !== 'down'
  return (
    <Card>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-sm text-gray-500 dark:text-gray-400">{title}</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
          {sub && <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">{sub}</p>}
        </div>
        {change && (
          <div className={"shrink-0 pt-1 text-sm font-medium " + (isGood ? "text-green-600" : "text-red-600")}>
            {trend === 'up' ? '↑ ' : '↓ '} {change}
          </div>
        )}
      </div>
    </Card>
  )
}

export function APIKeyManager() {
  interface ApiKey {
    id: string
    name: string
    prefix: string
    scopes: string[]
    created_at: string
    last_used: string | null
    revoked_at: string | null
  }
  const [keys, setKeys] = useState<ApiKey[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [creating, setCreating] = useState(false)
  const [newKey, setNewKey] = useState('')
  const [copied, setCopied] = useState(false)

  async function loadKeys() {
    setLoading(true)
    setError('')
    const res = await apiFetch('/v1/keys')
    if (!res) return
    if (!res.ok) {
      setError('Could not load API keys.')
      setLoading(false)
      return
    }
    setKeys(await res.json())
    setLoading(false)
  }

  useEffect(() => {
    loadKeys()
  }, [])

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    setCreating(true)
    setError('')
    setNewKey('')
    const res = await apiFetch('/v1/keys', {
      method: 'POST',
      body: JSON.stringify({ name: name.trim() || 'Untitled key' }),
    })
    if (!res) return
    if (!res.ok) {
      setError('Could not create API key.')
      setCreating(false)
      return
    }
    const data = await res.json()
    setNewKey(data.key)
    setName('')
    setCreating(false)
    loadKeys()
  }

  async function handleRevoke(id: string) {
    if (!confirm('Revoke this API key? It will stop working immediately.')) return
    const res = await apiFetch(`/v1/keys/${id}`, { method: 'DELETE' })
    if (res && res.ok) loadKeys()
  }

  function copyKey() {
    navigator.clipboard?.writeText(newKey).then(() => setCopied(true)).catch(() => {})
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">API Keys</h2>
        <form onSubmit={handleCreate} className="flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Key name (e.g. prod-app)"
            className="input w-56"
          />
          <button type="submit" disabled={creating} className="btn-primary">
            <Plus className="h-4 w-4 mr-2" />{creating ? 'Creating…' : 'Create API Key'}
          </button>
        </form>
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {newKey && (
        <Card title="Save this key now — it will not be shown again">
          <div className="flex flex-wrap items-center gap-2">
            <code className="flex-1 min-w-0 break-all rounded bg-gray-100 px-3 py-2 font-mono text-sm dark:bg-gray-800">{newKey}</code>
            <button onClick={copyKey} className="btn-secondary text-sm">
              <Copy className="h-4 w-4 mr-1" />{copied ? 'Copied' : 'Copy'}
            </button>
          </div>
        </Card>
      )}
      <Card title="Your API Keys">
        {loading ? (
          <div className="text-center py-8 text-gray-500">Loading…</div>
        ) : keys.length === 0 ? (
          <div className="text-center py-8 text-gray-500">No API keys yet. Create your first key to get started.</div>
        ) : (
          <div className="space-y-3">
            {keys.map((k) => (
              <div key={k.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-gray-200 p-4 dark:border-dark-border">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">{k.name}</p>
                  <p className="font-mono text-sm text-gray-500">
                    {k.prefix}… &middot; {k.scopes.join(', ')}
                  </p>
                  <p className="text-xs text-gray-400">
                    Created {k.created_at ? new Date(k.created_at).toLocaleDateString() : '—'}
                    {k.last_used ? ` · Last used ${new Date(k.last_used).toLocaleDateString()}` : ' · Never used'}
                  </p>
                </div>
                {k.revoked_at ? (
                  <span className="rounded-full bg-red-100 px-2 py-1 text-xs text-red-700 dark:bg-red-900/30 dark:text-red-300">Revoked</span>
                ) : (
                  <button onClick={() => handleRevoke(k.id)} className="btn-secondary text-sm">
                    <Trash2 className="h-4 w-4 mr-1" />Revoke
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}

interface UsageSummaryData {
  requests: number
  prompt_tokens: number
  completion_tokens: number
  total_cost_cents: number
  by_model: Record<string, { requests: number }>
  by_provider: Record<string, { requests: number }>
  period_start: string
  period_end: string
}

export function UsageCharts() {
  const [usage, setUsage] = useState<UsageSummaryData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    apiFetch('/v1/billing/usage/summary')
      .then(async (res) => {
        if (!res) return
        if (!res.ok) {
          setError('Could not load usage data.')
          return
        }
        setUsage(await res.json())
      })
      .catch(() => setError('Could not reach the gateway.'))
      .finally(() => setLoading(false))
  }, [])

  const models = usage
    ? Object.entries(usage.by_model).sort((a, b) => b[1].requests - a[1].requests)
    : []
  const providers = usage
    ? Object.entries(usage.by_provider).sort((a, b) => b[1].requests - a[1].requests)
    : []
  const maxModel = models.length ? Math.max(...models.map(([, d]) => d.requests)) : 0

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Usage Analytics</h2>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {loading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : !usage || usage.requests === 0 ? (
        <Card>
          <p className="py-8 text-center text-gray-500">
            No usage recorded yet this month. Send a chat completion and the
            totals below will fill in from real data.
          </p>
        </Card>
      ) : (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <p className="text-sm text-gray-500 dark:text-gray-400">Total Requests</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{usage.requests.toLocaleString()}</p>
            </Card>
            <Card>
              <p className="text-sm text-gray-500 dark:text-gray-400">Prompt Tokens</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{usage.prompt_tokens.toLocaleString()}</p>
            </Card>
            <Card>
              <p className="text-sm text-gray-500 dark:text-gray-400">Completion Tokens</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{usage.completion_tokens.toLocaleString()}</p>
            </Card>
          </div>
          <p className="text-xs text-gray-400">
            Cost is not shown — no per-model price table is configured yet, so
            no cost is invented here.
          </p>
          <div className="grid gap-4 md:grid-cols-2">
            <Card title="Requests by Model">
              <div className="space-y-3">
                {models.map(([model, d]) => (
                  <div key={model} className="flex items-center justify-between gap-3">
                    <span className="text-sm font-medium font-mono truncate">{model}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 h-2 rounded-full bg-gray-200 dark:bg-gray-700 overflow-hidden">
                        <div className="h-full bg-primary-500 rounded-full" style={{ width: `${maxModel ? (d.requests / maxModel) * 100 : 0}%` }} />
                      </div>
                      <span className="text-sm text-gray-500 w-14 text-right">{d.requests.toLocaleString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
            <Card title="Requests by Provider">
              <div className="space-y-3">
                {providers.map(([provider, d]) => (
                  <div key={provider} className="flex items-center justify-between text-sm">
                    <span className="font-medium">{provider}</span>
                    <span className="text-gray-500">{d.requests.toLocaleString()} requests</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  )
}

const FALLBACK_MODELS = [
  { id: 'glm-4-flash', name: 'GLM-4-Flash', provider: 'vLLM', context: '262K' },
  { id: 'qwen2.5-72b-instruct', name: 'Qwen 2.5 72B', provider: 'vLLM', context: '128K' },
  { id: 'deepseek-v4.1-flash', name: 'DeepSeek V4.1 Flash', provider: 'SGLang', context: '262K' },
  { id: 'meta-llama/Meta-Llama-3.1-70B-Instruct', name: 'Llama 3.1 70B', provider: 'vLLM', context: '128K' },
  { id: 'nvidia/Nemotron-3-Ultra', name: 'Nemotron 3 Ultra', provider: 'vLLM', context: '128K' },
]

export function ModelPlayground() {
  const [models, setModels] = useState(FALLBACK_MODELS)
  const [model, setModel] = useState(FALLBACK_MODELS[0].id)
  const [systemPrompt, setSystemPrompt] = useState('')
  const [prompt, setPrompt] = useState('')
  const [response, setResponse] = useState('')
  const [usage, setUsage] = useState<{ prompt_tokens?: number; completion_tokens?: number; total_tokens?: number } | null>(null)
  const [streaming, setStreaming] = useState(false)
  const [temperature, setTemperature] = useState(0.7)
  const [maxTokens, setMaxTokens] = useState(2048)
  const [error, setError] = useState('')

  // Real model list from the gateway; fall back to the static list if the
  // gateway cannot be reached (the static list may include models that
  // are not in the current plan — the API will answer 403 for those).
  useEffect(() => {
    apiFetch('/v1/models')
      .then(async (res) => {
        if (!res || !res.ok) return
        const data = await res.json()
        const ids = (data?.data || [])
          .map((m: { id: string; display_name?: string }) => ({
            id: m.id,
            name: m.display_name || m.id,
            provider: '',
            context: '',
          }))
          .filter((m: { id: string }) => m.id)
        if (ids.length > 0) {
          setModels(ids)
          setModel(ids[0].id)
        }
      })
      .catch(() => {})
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setStreaming(true)
    setResponse('')
    setUsage(null)
    setError('')
    try {
      const messages: Array<{ role: string; content: string }> = []
      if (systemPrompt.trim()) messages.push({ role: 'system', content: systemPrompt.trim() })
      messages.push({ role: 'user', content: prompt })
      const res = await apiFetch('/v1/chat/completions', {
        method: 'POST',
        body: JSON.stringify({ model, messages, temperature, max_tokens: maxTokens, stream: false }),
      })
      if (!res) return
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        setError(err?.detail || err?.error?.message || `Request failed (HTTP ${res.status})`)
        return
      }
      const data = await res.json()
      setResponse(data?.choices?.[0]?.message?.content || '(empty response)')
      if (data?.usage) setUsage(data.usage)
    } catch {
      setError('Could not reach the gateway.')
    } finally {
      setStreaming(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Model Playground</h2>
        <div className="flex items-center gap-4">
          <select value={model} onChange={(e) => setModel(e.target.value)} className="input w-auto">
            {models.map((m) => <option key={m.id} value={m.id}>{m.name}{m.provider ? ` (${m.provider})` : ''}</option>)}
          </select>
        </div>
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Input">
          <form onSubmit={handleSubmit} className="space-y-4 h-full">
            <div>
              <label className="block text-sm font-medium mb-1">System Prompt (optional)</label>
              <textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} className="input min-h-[80px] font-mono text-sm" placeholder="You are a helpful assistant..." />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">User Message</label>
              <textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} className="input min-h-[200px] font-mono text-sm" placeholder="Enter your prompt here..." />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium mb-1">Temperature: {temperature}</label>
                <input type="range" min="0" max="2" step="0.1" value={temperature} onChange={(e) => setTemperature(parseFloat(e.target.value))} className="w-full" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Max Tokens: {maxTokens}</label>
                <input type="range" min="100" max="8192" step="100" value={maxTokens} onChange={(e) => setMaxTokens(parseInt(e.target.value))} className="w-full" />
              </div>
            </div>
            <button type="submit" disabled={streaming || !prompt.trim()} className="btn-primary w-full">
              {streaming ? 'Generating...' : 'Generate'}
            </button>
          </form>
        </Card>
        <Card title="Output">
          <div className="min-h-[400px] max-h-[500px] overflow-y-auto p-4 bg-gray-50 dark:bg-gray-900/50 rounded-lg font-mono text-sm whitespace-pre-wrap">
            {response || <span className="text-gray-400">Response will appear here...</span>}
            {streaming && <span className="animate-pulse text-primary-500">▌</span>}
          </div>
          <div className="flex items-center justify-between mt-4 pt-4 border-t border-gray-200 dark:border-dark-border">
            <div className="flex items-center gap-2 text-sm text-gray-500">
              <span>Tokens: {usage ? (usage.total_tokens ?? '—') : '—'}</span>
              <span>Model: {model}</span>
            </div>
            <button className="btn-secondary text-sm" onClick={() => navigator.clipboard?.writeText(response).catch(() => {})} disabled={!response}><Copy className="h-4 w-4 mr-1" />Copy</button>
          </div>
        </Card>
      </div>
    </div>
  )
}

// Utility className constants (using imported cn from @/lib/utils)
const btnPrimary = "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
const btnSecondary = "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
const input = "w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
