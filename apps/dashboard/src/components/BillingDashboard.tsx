'use client'

import { useState, useEffect, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { apiFetch, getAccessToken } from '@/lib/auth'
import { CreditCard, RefreshCw, AlertCircle, CheckCircle, Loader2, XCircle, Clock, DollarSign, Receipt, Settings, Trash2, Download } from 'lucide-react'
import { cn } from '@/lib/utils'

// Types
interface Plan {
  id: string
  name: string
  display_name: string
  description: string
  monthly_price_cents: number
  models: string[]
  max_context: number
  max_streams: number
  features: Record<string, boolean>
  stripe_price_id: string | null
  is_active: boolean
  sort_order: number
}

interface Subscription {
  id: string
  status: 'active' | 'past_due' | 'canceled' | 'trialing' | 'incomplete'
  plan: Plan
  current_period_end: string
  cancel_at_period_end: boolean
  trial_end: string | null
  stripe_subscription_id: string | null
}

interface BillingEvent {
  id: string
  type: string
  amount_cents: number
  currency: string
  created_at: string
  payload: Record<string, any>
}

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

interface BillingState {
  subscription: Subscription | null
  plans: Plan[]
  billingEvents: BillingEvent[]
  usageSummary: UsageSummary | null
  loading: boolean
  error: string | null
  checkoutLoading: boolean
  portalLoading: boolean
}

// Utility functions
function formatCurrency(cents: number, currency = 'USD'): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
  }).format(cents / 100)
}

function formatDate(dateStr: string): string {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return '—'
  return d.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

function formatDateTime(dateStr: string): string {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return '—'
  return d.toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    active: 'text-green-600 bg-green-50 dark:bg-green-900/30 dark:text-green-400',
    past_due: 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/30 dark:text-yellow-400',
    canceled: 'text-red-600 bg-red-50 dark:bg-red-900/30 dark:text-red-400',
    trialing: 'text-blue-600 bg-blue-50 dark:bg-blue-900/30 dark:text-blue-400',
    incomplete: 'text-gray-600 bg-gray-50 dark:bg-gray-900/30 dark:text-gray-400',
  }
  return colors[status] || colors.incomplete
}

function getStatusIcon(status: string) {
  switch (status) {
    case 'active': return <CheckCircle className="h-4 w-4" />
    case 'past_due': return <AlertCircle className="h-4 w-4" />
    case 'canceled': return <XCircle className="h-4 w-4" />
    case 'trialing': return <Clock className="h-4 w-4" />
    default: return <Clock className="h-4 w-4" />
  }
}

// Components
type ButtonVariant = "primary" | "secondary" | "danger" | "ghost"

function Button({ className = "", children, disabled, loading, onClick, variant = "primary", ...props }: {
  className?: string
  children: React.ReactNode
  disabled?: boolean
  loading?: boolean
  onClick?: () => void
  variant?: ButtonVariant
}) {
  const variants: Record<ButtonVariant, string> = {
    primary: "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed",
    secondary: "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed",
    danger: "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed",
    ghost: "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed",
  }
  return (
    <button
      className={cn(variants[variant], className)}
      disabled={disabled || loading}
      onClick={onClick}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
      {children}
    </button>
  )
}

function Input({ className = "", ...props }: any) {
  return (
    <input
      className={cn("w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent", className)}
      {...props}
    />
  )
}

function Card({ title, children, className = "", footer }: { title?: string; children: React.ReactNode; className?: string; footer?: React.ReactNode }) {
  return (
    <div className={cn("bg-white dark:bg-dark-card rounded-xl border border-gray-200 dark:border-dark-border shadow-sm", className)}>
      {title && (
        <div className="px-6 py-4 border-b border-gray-200 dark:border-dark-border flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{title}</h3>
          {footer}
        </div>
      )}
      <div className="p-6">{children}</div>
    </div>
  )
}

function StatCard({ title, value, change, trend, icon: Icon }: { title: string; value: string; change?: string; trend?: 'up' | 'down'; icon?: React.ComponentType<{ className?: string }> }) {
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          {Icon && <div className="p-2 bg-primary-100 dark:bg-primary-900/30 rounded-lg text-primary-600 dark:text-primary-400"><Icon className="h-5 w-5" /></div>}
          <div>
            <p className="text-sm text-gray-500 dark:text-gray-400">{title}</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
          </div>
        </div>
        {change && (
          <div className={cn("text-sm font-medium", trend === 'up' ? "text-green-600" : "text-red-600")}>
            {trend === 'up' ? '↑ ' : '↓ '} {change}
          </div>
        )}
      </div>
    </Card>
  )
}

function PlanCard({ plan, currentPlanId, onSelect, loading, isCurrent }: { plan: Plan; currentPlanId: string | null; onSelect: (planId: string) => void; loading: boolean; isCurrent: boolean }) {
  const price = formatCurrency(plan.monthly_price_cents)
  const isFree = plan.monthly_price_cents === 0

  return (
    <div className={cn(
      "relative p-6 rounded-xl border-2 transition-all",
      isCurrent
        ? "border-primary-500 bg-primary-50 dark:bg-primary-900/20"
        : "border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600"
    )}>
      {isCurrent && (
        <div className="absolute -top-3 -right-3 bg-primary-500 text-white text-xs font-bold px-2 py-1 rounded-full">Current</div>
      )}
      <div className="mb-4">
        <h4 className="text-xl font-bold text-gray-900 dark:text-white">{plan.display_name}</h4>
        {plan.description && <p className="text-gray-500 dark:text-gray-400 mt-1 text-sm">{plan.description}</p>}
      </div>
      <div className="mb-4">
        <span className={cn("text-3xl font-bold text-gray-900 dark:text-white", isFree && "text-green-600")}>
          {isFree ? 'Free' : `${price}/month`}
        </span>
        {!isFree && <span className="text-gray-500 dark:text-gray-400 ml-2">billed monthly</span>}
      </div>
      <ul className="space-y-2 mb-6">
        <li className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-300">
          <CheckCircle className="h-4 w-4 text-green-500" /> {plan.max_streams} concurrent stream{plan.max_streams !== 1 ? 's' : ''}
        </li>
        <li className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-300">
          <CheckCircle className="h-4 w-4 text-green-500" /> {plan.max_context.toLocaleString()} context window
        </li>
        <li className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-300">
          <CheckCircle className="h-4 w-4 text-green-500" /> {plan.models.length} available models
        </li>
        {Object.entries(plan.features || {}).filter(([, v]) => v).map(([k]) => (
          <li key={k} className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-300">
            <CheckCircle className="h-4 w-4 text-green-500" /> {k.replace(/_/g, ' ')}
          </li>
        ))}
      </ul>
      <Button
        onClick={() => onSelect(plan.id)}
        disabled={loading || isCurrent}
        variant={isCurrent ? 'ghost' : 'primary'}
        className="w-full"
      >
        {isCurrent ? 'Current Plan' : isFree ? 'Select Free Plan' : 'Upgrade'}
      </Button>
    </div>
  )
}

// Main Dashboard
export function BillingDashboard() {
  const [state, setState] = useState<BillingState>({
    subscription: null,
    plans: [],
    billingEvents: [],
    usageSummary: null,
    loading: true,
    error: null,
    checkoutLoading: false,
    portalLoading: false,
  })
  const [activeTab, setActiveTab] = useState<'subscription' | 'plans' | 'history' | 'usage'>('plans')
  const router = useRouter()

  const fetchData = useCallback(async () => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    try {
      if (!getAccessToken()) {
        router.push('/login')
        return
      }
      const [subRes, plansRes, eventsRes, usageRes] = await Promise.allSettled([
        apiFetch('/v1/billing/subscription'),
        apiFetch('/v1/billing/plans'),
        apiFetch('/v1/billing/events'),
        apiFetch('/v1/billing/usage/summary'),
      ])

      if (subRes.status === 'fulfilled' && subRes.value && subRes.value.ok) {
        const rawSub = await subRes.value.json()
        // Backend returns the subscription object directly, or
        // {"subscription": null} when there is none — normalise both.
        const sub = rawSub && typeof rawSub === 'object' && 'subscription' in rawSub ? rawSub.subscription : rawSub
        setState(prev => ({ ...prev, subscription: sub ?? null }))
      }
      if (plansRes.status === 'fulfilled' && plansRes.value && plansRes.value.ok) {
        const plans = await plansRes.value.json()
        setState(prev => ({ ...prev, plans: Array.isArray(plans) ? plans : [] }))
      }
      if (eventsRes.status === 'fulfilled' && eventsRes.value && eventsRes.value.ok) {
        const events = await eventsRes.value.json()
        setState(prev => ({ ...prev, billingEvents: Array.isArray(events) ? events : [] }))
      }
      if (usageRes.status === 'fulfilled' && usageRes.value && usageRes.value.ok) {
        const usage = await usageRes.value.json()
        setState(prev => ({ ...prev, usageSummary: usage }))
      }
      // A 401 already redirects to /login inside apiFetch (which returns
      // null); any other failed subscription request is surfaced instead
      // of failing silently with an empty page.
      if (subRes.status !== 'fulfilled' || !subRes.value || !subRes.value.ok) {
        const status = subRes.status === 'fulfilled' && subRes.value ? subRes.value.status : 0
        if (status !== 401) {
          setState(prev => ({ ...prev, error: `Failed to load billing data (HTTP ${status || 'network error'})` }))
        }
      }
    } catch (err) {
      setState(prev => ({ ...prev, error: 'Failed to load billing data' }))
    } finally {
      setState(prev => ({ ...prev, loading: false }))
    }
  }, [router])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleCheckout = async (planId: string) => {
    setState(prev => ({ ...prev, checkoutLoading: true }))
    try {
      if (!getAccessToken()) {
        router.push('/login')
        return
      }
      const res = await apiFetch('/v1/billing/checkout', {
        method: 'POST',
        body: JSON.stringify({ plan_id: planId }),
      })
      if (!res) return
      if (res.ok) {
        const { url } = await res.json()
        window.location.href = url
      } else {
        const err = await res.json()
        alert(err.detail || 'Failed to create checkout session')
      }
    } catch {
      alert('Failed to create checkout session')
    } finally {
      setState(prev => ({ ...prev, checkoutLoading: false }))
    }
  }

  const handlePortal = async () => {
    setState(prev => ({ ...prev, portalLoading: true }))
    try {
      if (!getAccessToken()) {
        router.push('/login')
        return
      }
      const res = await apiFetch('/v1/billing/portal', {
        method: 'POST',
      })
      if (!res) return
      if (res.ok) {
        const { url } = await res.json()
        window.location.href = url
      } else {
        const err = await res.json()
        alert(err.detail || 'Failed to open billing portal')
      }
    } catch {
      alert('Failed to open billing portal')
    } finally {
      setState(prev => ({ ...prev, portalLoading: false }))
    }
  }

  const handleCancel = async () => {
    if (!confirm('Cancel subscription at period end? You\'ll retain access until the billing period ends.')) return
    try {
      if (!getAccessToken()) {
        router.push('/login')
        return
      }
      const res = await apiFetch('/v1/billing/cancel', {
        method: 'POST',
        body: JSON.stringify({ at_period_end: true }),
      })
      if (!res) return
      if (res.ok) {
        fetchData()
      } else {
        const err = await res.json()
        alert(err.detail || 'Failed to cancel subscription')
      }
    } catch {
      alert('Failed to cancel subscription')
    }
  }

  if (state.loading) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-4">
          {[1,2,3,4].map(i => (
            <Card key={i} className="p-4 animate-pulse">
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-2" />
              <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/2" />
            </Card>
          ))}
        </div>
        <Card className="animate-pulse">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/4 mb-4" />
          <div className="space-y-3">
            {[1,2,3].map(i => <div key={i} className="h-4 bg-gray-200 dark:bg-gray-700 rounded" />)}
          </div>
        </Card>
      </div>
    )
  }

  if (state.error) {
    return (
      <Card className="text-center py-12">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Unable to load billing</h3>
        <p className="text-gray-500 dark:text-gray-400 mb-4">{state.error}</p>
        <Button onClick={fetchData}>Retry</Button>
      </Card>
    )
  }

  const currentPlanId = state.subscription?.plan?.id || null
  const isSubscriptionActive = state.subscription?.status === 'active' || state.subscription?.status === 'trialing'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Billing & Subscription</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Manage your plan, payment method, and billing history</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={fetchData} disabled={state.loading}>
            <RefreshCw className="h-4 w-4 mr-2" /> Refresh
          </Button>
        </div>
      </div>

      {/* Subscription Status */}
      <Card title="Current Subscription" footer={
        state.subscription && (
          <div className="flex items-center gap-2">
            {isSubscriptionActive && state.subscription.cancel_at_period_end && (
              <span className="text-sm text-yellow-600 dark:text-yellow-400 flex items-center gap-1">
                <Clock className="h-3 w-3" /> Cancels at period end
              </span>
            )}
          </div>
        )
      }>
        {state.subscription ? (
          <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-5">
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Plan</p>
              <p className="text-xl font-bold text-gray-900 dark:text-white">{state.subscription.plan?.display_name || 'Unknown'}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Status</p>
              <div className="flex items-center gap-2 mt-1">
                <span className={cn("inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium", getStatusColor(state.subscription.status))}>
                  {getStatusIcon(state.subscription.status)}
                  {(state.subscription.status || 'unknown').replace('_', ' ')}
                </span>
              </div>
            </div>
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Billing Period</p>
              <p className="text-lg font-medium text-gray-900 dark:text-white mt-1">
                {formatDate(state.subscription.current_period_end)}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Monthly Cost</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white mt-1">
                {formatCurrency(state.subscription.plan?.monthly_price_cents || 0)}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Streams</p>
              <p className="text-lg font-medium text-gray-900 dark:text-white mt-1">
                {state.subscription.plan?.max_streams || 1}
              </p>
            </div>
          </div>
        ) : (
          <div className="text-center py-8">
            <CreditCard className="h-12 w-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">No active subscription</h3>
            <p className="text-gray-500 dark:text-gray-400 mb-4">Select a plan below to get started</p>
          </div>
        )}

        {state.subscription && isSubscriptionActive && (
          <div className="mt-6 pt-6 border-t border-gray-200 dark:border-dark-border flex flex-wrap gap-3">
            <Button variant="secondary" onClick={handlePortal} loading={state.portalLoading}>
              <Settings className="h-4 w-4 mr-2" /> Manage Billing
            </Button>
            <Button variant="danger" onClick={handleCancel}>
              <Trash2 className="h-4 w-4 mr-2" /> Cancel Subscription
            </Button>
          </div>
        )}
      </Card>

      {/* Tabs */}
      <div className="border-b border-gray-200 dark:border-dark-border">
        <nav className="flex gap-6" aria-label="Billing tabs">
          {[
            { id: 'plans', label: 'Plans', icon: CreditCard },
            { id: 'history', label: 'Billing History', icon: Receipt },
            { id: 'usage', label: 'Usage', icon: DollarSign },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={cn(
                "flex items-center gap-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors",
                activeTab === tab.id
                  ? "border-primary-500 text-primary-600 dark:text-primary-400"
                  : "border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
              )}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'plans' && (
        <div className="space-y-6">
          <Card title="Available Plans">
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {state.plans.filter(p => p.is_active).length === 0 && (
                <p className="text-gray-500 dark:text-gray-400 py-8 text-center col-span-full">No plans available yet</p>
              )}
              {state.plans.filter(p => p.is_active).map(plan => (
                <PlanCard
                  key={plan.id}
                  plan={plan}
                  currentPlanId={currentPlanId}
                  onSelect={handleCheckout}
                  loading={state.checkoutLoading}
                  isCurrent={plan.id === currentPlanId}
                />
              ))}
            </div>
          </Card>
        </div>
      )}

      {activeTab === 'history' && (
        <Card title="Billing History">
          {state.billingEvents.length === 0 ? (
            <div className="text-center py-8 text-gray-500 dark:text-gray-400">
              <Receipt className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>No billing events yet</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="text-left text-sm text-gray-500 dark:text-gray-400 border-b border-gray-200 dark:border-dark-border">
                    <th className="pb-3 font-medium">Date</th>
                    <th className="pb-3 font-medium">Event</th>
                    <th className="pb-3 font-medium">Amount</th>
                    <th className="pb-3 font-medium">Status</th>
                    <th className="pb-3 font-medium">Details</th>
                  </tr>
                </thead>
                <tbody>
                  {state.billingEvents.map(event => (
                    <tr key={event.id} className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                      <td className="py-3 text-sm text-gray-900 dark:text-white">{formatDateTime(event.created_at)}</td>
                      <td className="py-3 text-sm text-gray-600 dark:text-gray-300">{event.type.replace(/_/g, ' ')}</td>
                      <td className="py-3 text-sm font-medium text-gray-900 dark:text-white">
                        {event.amount_cents ? formatCurrency(event.amount_cents, event.currency) : '—'}
                      </td>
                      <td className="py-3">
                        <span className={cn(
                          "inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium",
                          event.type.includes('paid') || event.type.includes('succeeded')
                            ? "text-green-600 bg-green-50 dark:bg-green-900/30 dark:text-green-400"
                            : event.type.includes('failed')
                            ? "text-red-600 bg-red-50 dark:bg-red-900/30 dark:text-red-400"
                            : "text-gray-600 bg-gray-50 dark:bg-gray-900/30 dark:text-gray-400"
                        )}>
                          {event.type.includes('paid') || event.type.includes('succeeded') ? 'Paid' :
                           event.type.includes('failed') ? 'Failed' : 'Processed'}
                        </span>
                      </td>
                      <td className="py-3">
                        <button
                          onClick={() => navigator.clipboard.writeText(JSON.stringify(event.payload, null, 2))}
                          className="text-sm text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300 flex items-center gap-1"
                        >
                          <Download className="h-3 w-3" /> JSON
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {activeTab === 'usage' && state.usageSummary && (
        <div className="space-y-6">
          <Card title="Usage This Period" footer={
            <span className="text-sm text-gray-500 dark:text-gray-400">
              Period: {formatDate(state.usageSummary.period_start || '')} - {formatDate(state.usageSummary.period_end || '')}
            </span>
          }>
            <div className="grid gap-4 md:grid-cols-4">
              <StatCard title="Total Requests" value={state.usageSummary.requests.toLocaleString()} icon={DollarSign} />
              <StatCard title="Prompt Tokens" value={state.usageSummary.prompt_tokens.toLocaleString()} icon={DollarSign} />
              <StatCard title="Completion Tokens" value={state.usageSummary.completion_tokens.toLocaleString()} icon={DollarSign} />
              <StatCard title="Estimated Cost" value={formatCurrency(state.usageSummary.total_cost_cents)} icon={DollarSign} />
            </div>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card title="By Model">
              <div className="space-y-3">
                {Object.entries(state.usageSummary.by_model || {}).map(([model, data]) => (
                  <div key={model} className="flex items-center justify-between">
                    <span className="text-sm font-medium">{model}</span>
                    <div className="flex items-center gap-3 text-sm text-gray-500 dark:text-gray-400">
                      <span>{data.requests} req</span>
                      <span>{data.tokens.toLocaleString()} tok</span>
                      <span className="font-medium text-gray-900 dark:text-white">{formatCurrency(data.cost_cents)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card title="By Provider">
              <div className="space-y-3">
                {Object.entries(state.usageSummary.by_provider || {}).map(([provider, data]) => (
                  <div key={provider} className="flex items-center justify-between">
                    <span className="text-sm font-medium capitalize">{provider}</span>
                    <div className="flex items-center gap-3 text-sm text-gray-500 dark:text-gray-400">
                      <span>{data.requests} req</span>
                      <span>{data.tokens.toLocaleString()} tok</span>
                      <span className="font-medium text-gray-900 dark:text-white">{formatCurrency(data.cost_cents)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}
      {activeTab === 'usage' && !state.usageSummary && !state.loading && (
        <Card title="Usage This Period">
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <p>No usage data available yet</p>
          </div>
        </Card>
      )}
    </div>
  )
}