'use client'

import { ReactNode, useState, FormEvent, ChangeEvent } from 'react'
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
      <Sidebar open={sidebarOpen} activeTab="overview" onTabChange={() => {}} />
      <div className={"transition-all duration-300 " + (sidebarOpen ? "lg:pl-64" : "lg:pl-16")}>
        <Header onMenuClick={onSidebarToggle} />
        <main className="p-6">{children}</main>
      </div>
    </div>
  )
}

export function Sidebar({ open, activeTab, onTabChange }: { open: boolean; activeTab: string; onTabChange: (tab: string) => void }) {
  return (
    <aside className={"fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-dark-card border-r border-gray-200 dark:border-dark-border transition-all duration-300" + (!open ? " lg:w-16" : "")}>
      <div className="flex h-16 items-center justify-between px-4 border-b border-gray-200 dark:border-dark-border">
        <h1 className="text-xl font-bold text-primary-600 dark:text-primary-400">Quantum Gateway</h1>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1" aria-label="Main navigation">
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400" onClick={() => onTabChange('overview')}>
          <BarChart3 className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Overview</span>
        </button>
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white" onClick={() => onTabChange('keys')}>
          <Key className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>API Keys</span>
        </button>
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white" onClick={() => onTabChange('usage')}>
          <BarChart3 className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Usage</span>
        </button>
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white" onClick={() => onTabChange('playground')}>
          <Play className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Playground</span>
        </button>
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white" onClick={() => onTabChange('billing')}>
          <CreditCard className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
          <span>Billing</span>
        </button>
      </nav>
      <div className="p-3 border-t border-gray-200 dark:border-dark-border">
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800">
          <Settings className="h-5 w-5" />
          <span>Settings</span>
        </button>
        <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20">
          <LogOut className="h-5 w-5" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  )
}

export function Header({ onMenuClick }: { onMenuClick: () => void }) {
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
              <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-gray-800">
                <div className="w-2 h-2 rounded-full bg-green-500" />
                <span className="text-xs font-medium text-gray-700 dark:text-gray-300">developer@quantum.io</span>
              </div>
              <button className="p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800" aria-label="User menu">
                <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M24 20.993V24H0v-2.996A14.977 14.977 0 0112.004 15c4.904 0 9.26 2.354 11.996 5.993zM16.002 8.999a4 4 0 11-8 0 4 4 0 018 0z" />
                </svg>
              </button>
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

export function StatCard({ title, value, change, trend }: { title: string; value: string; change: string; trend: 'up' | 'down' }) {
  return (
    <Card>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-500 dark:text-gray-400">{title}</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
        </div>
        <div className={"text-sm font-medium " + (trend === 'up' ? "text-green-600" : "text-red-600")}>
          {trend === 'up' ? '↑ ' : '↓ '} {change}
        </div>
      </div>
    </Card>
  )
}

export function APIKeyManager() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">API Keys</h2>
        <button className="btn-primary"><Plus className="h-4 w-4 mr-2" />Create API Key</button>
      </div>
      <Card title="Your API Keys">
        <div className="text-center py-8 text-gray-500">No API keys yet. Create your first key to get started.</div>
      </Card>
    </div>
  )
}

export function UsageCharts() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Usage Analytics</h2>
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <Card title="Requests Over Time" className="md:col-span-2">
          <div className="h-64 flex items-end justify-around p-4">
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, i) => (
              <div key={day} className="flex flex-col items-center gap-1">
                <div className="w-8 bg-primary-500 rounded-t transition-all hover:bg-primary-600" style={{ height: `${[20, 45, 30, 55, 40, 60, 35][i]}%` }} />
                <span className="text-xs text-gray-500">{day}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card title="Tokens by Model">
          <div className="space-y-3">
            {[
              { model: 'glm-4-flash', tokens: '1.2M', color: 'bg-blue-500' },
              { model: 'qwen2.5-72b', tokens: '800K', color: 'bg-green-500' },
              { model: 'deepseek-v4.1', tokens: '400K', color: 'bg-purple-500' },
            ].map((item) => (
              <div key={item.model} className="flex items-center justify-between">
                <span className="text-sm font-medium">{item.model}</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 rounded-full bg-gray-200 dark:bg-gray-700 overflow-hidden">
                    <div className={`h-full ${item.color} rounded-full`} style={{ width: '80%' }} />
                  </div>
                  <span className="text-sm text-gray-500">{item.tokens}</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}

export function ModelPlayground() {
  const [model, setModel] = useState('glm-4-flash')
  const [prompt, setPrompt] = useState('')
  const [response, setResponse] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [temperature, setTemperature] = useState(0.7)
  const [maxTokens, setMaxTokens] = useState(2048)

  const models = [
    { id: 'glm-4-flash', name: 'GLM-4-Flash', provider: 'vLLM', context: '262K' },
    { id: 'qwen2.5-72b-instruct', name: 'Qwen 2.5 72B', provider: 'vLLM', context: '128K' },
    { id: 'deepseek-v4.1-flash', name: 'DeepSeek V4.1 Flash', provider: 'SGLang', context: '262K' },
    { id: 'meta-llama/Meta-Llama-3.1-70B-Instruct', name: 'Llama 3.1 70B', provider: 'vLLM', context: '128K' },
    { id: 'nvidia/Nemotron-3-Ultra', name: 'Nemotron 3 Ultra', provider: 'vLLM', context: '128K' },
  ]

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setStreaming(true)
    setResponse('')
    const mockResponse = `This is a simulated response from ${model}. In a real implementation, this would stream from the selected provider.`
    for (let i = 0; i < mockResponse.length; i++) {
      await new Promise(r => setTimeout(r, 20))
      setResponse(mockResponse.slice(0, i + 1))
    }
    setStreaming(false)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Model Playground</h2>
        <div className="flex items-center gap-4">
          <select value={model} onChange={(e) => setModel(e.target.value)} className="input w-auto">
            {models.map((m) => <option key={m.id} value={m.id}>{m.name} ({m.provider})</option>)}
          </select>
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Input">
          <form onSubmit={handleSubmit} className="space-y-4 h-full">
            <div>
              <label className="block text-sm font-medium mb-1">System Prompt (optional)</label>
              <textarea className="input min-h-[80px] font-mono text-sm" placeholder="You are a helpful assistant..." />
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
              <span>Tokens: ~{Math.ceil((prompt.length + response.length) / 4)}</span>
              <span>Model: {model}</span>
            </div>
            <button className="btn-secondary text-sm"><Copy className="h-4 w-4 mr-1" />Copy</button>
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
