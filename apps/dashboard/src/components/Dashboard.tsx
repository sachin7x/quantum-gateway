'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { AppShell, DashboardTab } from './AppShell'
import { BillingDashboard } from './BillingDashboard'
import { Card, StatCard, APIKeyManager, UsageCharts, ModelPlayground } from './ui'
import { apiFetch, getAccessToken, getStoredUser } from '@/lib/auth'

interface UsageSummary {
  requests: number
  prompt_tokens: number
  completion_tokens: number
  total_cost_cents: number
  by_model: Record<string, { requests: number; tokens: number; cost_cents: number }>
  by_provider: Record<string, { requests: number; tokens: number; cost_cents: number }>
  period_start: string
  period_end: string
}

export function Dashboard() {
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<DashboardTab>('overview')
  const [userEmail, setUserEmail] = useState<string | undefined>(undefined)
  const [checked, setChecked] = useState(false)

  useEffect(() => {
    if (!getAccessToken()) {
      router.replace('/login')
      return
    }
    const u = getStoredUser()
    if (u?.email) setUserEmail(u.email)
    setChecked(true)
    // Prefer the server's answer for the displayed email (the stored
    // token may be an API key with no stored user record).
    apiFetch('/v1/auth/me')
      .then(async (res) => {
        if (res && res.ok) {
          const me = await res.json()
          if (me?.email) setUserEmail(me.email)
        }
      })
      .catch(() => {})
  }, [router])

  if (!checked) return null

  return (
    <AppShell
      activeTab={activeTab}
      onTabChange={setActiveTab}
      userEmail={userEmail}
    >
      {activeTab === 'overview' && <OverviewTab />}
      {activeTab === 'keys' && <APIKeyManager />}
      {activeTab === 'usage' && <UsageCharts />}
      {activeTab === 'playground' && <ModelPlayground />}
      {activeTab === 'billing' && <BillingDashboard />}
    </AppShell>
  )
}

function OverviewTab() {
  const [usage, setUsage] = useState<UsageSummary | null>(null)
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

  const totalTokens =
    (usage?.prompt_tokens || 0) + (usage?.completion_tokens || 0)
  const models = usage
    ? Object.entries(usage.by_model).sort(
        (a, b) => b[1].requests - a[1].requests,
      )
    : []
  const providers = usage
    ? Object.entries(usage.by_provider).sort(
        (a, b) => b[1].requests - a[1].requests,
      )
    : []

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Requests"
          value={loading ? '…' : (usage?.requests ?? 0).toLocaleString()}
        />
        <StatCard
          title="Tokens Used"
          value={loading ? '…' : totalTokens.toLocaleString()}
        />
        {/* No real source for these two yet — show a dash, never a
            invented number or a fake trend. */}
        <StatCard title="Avg Latency" value="—" sub="Not tracked yet" />
        <StatCard title="Error Rate" value="—" sub="Not tracked yet" />
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Recent Activity">
          {loading ? (
            <p className="text-sm text-gray-500">Loading…</p>
          ) : models.length === 0 ? (
            <p className="text-sm text-gray-500">
              No requests recorded this month yet. Send a chat completion and
              it will show up here.
            </p>
          ) : (
            <div className="space-y-2">
              {models.map(([model, d]) => (
                <div key={model} className="flex justify-between text-sm">
                  <span className="font-mono">{model}</span>
                  <span className="text-gray-500">
                    {d.requests.toLocaleString()} requests
                  </span>
                </div>
              ))}
            </div>
          )}
        </Card>
        <Card title="Provider Health">
          {loading ? (
            <p className="text-sm text-gray-500">Loading…</p>
          ) : providers.length === 0 ? (
            <p className="text-sm text-gray-500">
              No provider usage recorded this month yet.
            </p>
          ) : (
            <div className="space-y-2">
              {providers.map(([provider, d]) => (
                <div
                  key={provider}
                  className="flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    <span className="text-green-500">●</span>
                    <span>{provider}</span>
                  </span>
                  <span className="text-sm text-gray-500">
                    {d.requests.toLocaleString()} requests
                  </span>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
