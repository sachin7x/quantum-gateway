'use client'

import { useState } from 'react'
import { Layout, Sidebar, Header, Content, Card, StatCard, APIKeyManager, UsageCharts, ModelPlayground } from './ui'

export function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [activeTab, setActiveTab] = useState<'overview' | 'keys' | 'usage' | 'playground' | 'billing'>('overview')

  const handleTabChange = (tab: string) => {
    setActiveTab(tab as 'overview' | 'keys' | 'usage' | 'playground' | 'billing')
  }

  return (
    <Layout sidebarOpen={sidebarOpen} onSidebarToggle={() => setSidebarOpen(!sidebarOpen)}>
      <Sidebar open={sidebarOpen} activeTab={activeTab} onTabChange={handleTabChange} />
      <Header onMenuClick={() => setSidebarOpen(!sidebarOpen)} />
      <Content>
        {activeTab === 'overview' && <OverviewTab />}
        {activeTab === 'keys' && <APIKeyManager />}
        {activeTab === 'usage' && <UsageCharts />}
        {activeTab === 'playground' && <ModelPlayground />}
        {activeTab === 'billing' && <BillingTab />}
      </Content>
    </Layout>
  )
}

function OverviewTab() {
  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Requests" value="12,345" change="+12%" trend="up" />
        <StatCard title="Tokens Used" value="2.4M" change="+8%" trend="up" />
        <StatCard title="Avg Latency" value="245ms" change="-5%" trend="down" />
        <StatCard title="Error Rate" value="0.3%" change="-0.1%" trend="down" />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Recent Activity">
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>glm-4-flash</span>
              <span className="text-green-500">2.1s</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>qwen2.5-72b</span>
              <span className="text-blue-500">1.8s</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>deepseek-v4.1</span>
              <span className="text-purple-500">3.2s</span>
            </div>
          </div>
        </Card>
        <Card title="Provider Health">
          <div className="space-y-2">
            <ProviderStatus name="vLLM GLM" status="healthy" />
            <ProviderStatus name="OpenRouter" status="healthy" />
            <ProviderStatus name="Together.ai" status="degraded" />
          </div>
        </Card>
      </div>
    </div>
  )
}

function ProviderStatus({ name, status }: { name: string; status: 'healthy' | 'degraded' | 'down' }) {
  const colors = {
    healthy: 'text-green-500',
    degraded: 'text-yellow-500',
    down: 'text-red-500',
  }
  return (
    <div className="flex items-center justify-between">
      <span>{name}</span>
      <span className={colors[status]}>● {status}</span>
    </div>
  )
}

function BillingTab() {
  return (
    <Card title="Billing & Subscription">
      <div className="space-y-4">
        <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
          <h4 className="font-medium text-green-800 dark:text-green-200">Professional Plan</h4>
          <p className="text-sm text-green-600 dark:text-green-400">$199/month • 4 concurrent streams • 262K context</p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <p className="text-sm text-gray-500">Current Period</p>
            <p className="text-2xl font-bold">$199.00</p>
          </div>
          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <p className="text-sm text-gray-500">Usage This Month</p>
            <p className="text-2xl font-bold">$0.00</p>
          </div>
          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
            <p className="text-sm text-gray-500">Next Billing</p>
            <p className="text-2xl font-bold">Dec 15, 2024</p>
          </div>
        </div>
      </div>
    </Card>
  )
}
