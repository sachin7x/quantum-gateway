'use client'

import { useState } from 'react'
import { cn } from '@/lib/utils'
import { Layout, Sidebar, Header, Content, Card, StatCard } from './components/ui'

const users = [
  { id: '1', email: 'user1@example.com', name: 'John Doe', role: 'admin', plan: 'professional', created: '2024-01-15', status: 'active' },
  { id: '2', email: 'user2@example.com', name: 'Jane Smith', role: 'developer', plan: 'starter', created: '2024-02-20', status: 'active' },
  { id: '3', email: 'user3@example.com', name: 'Bob Wilson', role: 'viewer', plan: 'free', created: '2024-03-10', status: 'inactive' },
]

const plans = [
  { id: '1', name: 'Starter', price: 0, streams: 1, context: '128K', users: 12 },
  { id: '2', name: 'Developer', price: 49, streams: 2, context: '262K', users: 8 },
  { id: '3', name: 'Professional', price: 199, streams: 4, context: '262K', users: 5 },
  { id: '4', name: 'Enterprise', price: 999, streams: 8, context: '262K', users: 2 },
]

export default function Admin() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [activeTab, setActiveTab] = useState<'users' | 'plans' | 'providers' | 'analytics'>('users')

  return (
    <Layout sidebarOpen={sidebarOpen} onSidebarToggle={() => setSidebarOpen(!sidebarOpen)}>
      <Sidebar open={sidebarOpen} activeTab={activeTab} onTabChange={setActiveTab} />
      <Header onMenuClick={() => setSidebarOpen(!sidebarOpen)} />
      <Content>
        {activeTab === 'users' && <UsersTab />}
        {activeTab === 'plans' && <PlansTab />}
        {activeTab === 'providers' && <ProvidersTab />}
        {activeTab === 'analytics' && <AnalyticsTab />}
      </Content>
    </Layout>
  )
}

function UsersTab() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Users</h2>
        <button className="btn-primary">
          <Plus className="h-4 w-4 mr-2" />
          Invite User
        </button>
      </div>

      <Card title="All Users">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-500 dark:text-gray-400 border-b border-gray-200 dark:border-dark-border">
                <th className="pb-3 font-medium">Name</th>
                <th className="pb-3 font-medium">Email</th>
                <th className="pb-3 font-medium">Role</th>
                <th className="pb-3 font-medium">Plan</th>
                <th className="pb-3 font-medium">Created</th>
                <th className="pb-3 font-medium">Status</th>
                <th className="pb-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-dark-border">
              {users.map((user) => (
                <tr key={user.id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
                  <td className="py-4 font-medium text-gray-900 dark:text-white">{user.name}</td>
                  <td className="py-4 text-sm text-gray-600 dark:text-gray-400">{user.email}</td>
                  <td className="py-4">
                    <span className="px-2 py-0.5 text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">
                      {user.role}
                    </span>
                  </td>
                  <td className="py-4 text-sm text-gray-500 dark:text-gray-400">{user.plan}</td>
                  <td className="py-4 text-sm text-gray-500 dark:text-gray-400">{user.created}</td>
                  <td className="py-4">
                    <span className={cn(
                      "px-2 py-0.5 text-xs rounded",
                      user.status === 'active' ? "bg-green-100 text-green-700 dark:bg-green-900/30 text-green-300" : "bg-red-100 text-red-700 dark:bg-red-900/30 text-red-300"
                    )}>
                      {user.status}
                    </span>
                  </td>
                  <td className="py-4">
                    <div className="flex items-center gap-2">
                      <button className="p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800" aria-label="Edit user">
                        <Edit className="h-4 w-4" />
                      </button>
                      <button className="p-2 rounded-lg text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20" aria-label="Delete user">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}

function PlansTab() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Plans</h2>
        <button className="btn-primary">
          <Plus className="h-4 w-4 mr-2" />
          Create Plan
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {plans.map((plan) => (
          <Card key={plan.id} className="h-full">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{plan.name}</h3>
              <span className="text-2xl font-bold text-gray-900 dark:text-white">${plan.price}</span>
            </div>
            <div className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <div className="flex justify-between"><span>Streams</span><span className="font-medium">{plan.streams}</span></div>
              <div className="flex justify-between"><span>Context</span><span className="font-medium">{plan.context}</span></div>
              <div className="flex justify-between"><span>Users</span><span className="font-medium">{plan.users}</span></div>
            </div>
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-dark-border">
              <button className="btn-secondary w-full text-sm">Edit Plan</button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  )
}

function ProvidersTab() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Providers</h2>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {[
          { name: 'vLLM GLM', type: 'vLLM', model: 'glm-4-flash', status: 'healthy', url: 'http://vllm-glm:8000/v1' },
          { name: 'vLLM Qwen', type: 'vLLM', model: 'qwen2.5-72b', status: 'healthy', url: 'http://vllm-qwen:8000/v1' },
          { name: 'vLLM Llama', type: 'vLLM', model: 'llama-3.1-70b', status: 'healthy', url: 'http://vllm-llama:8000/v1' },
          { name: 'OpenRouter', type: 'OpenRouter', model: '300+ models', status: 'healthy', url: 'https://openrouter.ai/api/v1' },
          { name: 'Together.ai', type: 'Together.ai', model: '100+ models', status: 'degraded', url: 'https://api.together.xyz/v1' },
        ].map((provider) => (
          <Card key={provider.name}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{provider.name}</h3>
              <span className={cn(
                "px-2 py-1 text-xs rounded-full",
                provider.status === 'healthy' ? "bg-green-100 text-green-700 dark:bg-green-900/30 text-green-300" : 
                provider.status === 'degraded' ? "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 text-yellow-300" :
                "bg-red-100 text-red-700 dark:bg-red-900/30 text-red-300"
              )}>
                {provider.status}
              </span>
            </div>
            <div className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <div className="flex justify-between"><span>Type</span><span className="font-medium">{provider.type}</span></div>
              <div className="flex justify-between"><span>Model</span><span className="font-medium font-mono">{provider.model}</span></div>
              <div className="flex justify-between"><span>URL</span><span className="font-mono text-xs truncate max-w-[150px]">{provider.url}</span></div>
            </div>
            <button className="btn-secondary w-full mt-4 text-sm">View Details</button>
          </Card>
        ))}
      </div>
    </div>
  )
}

function AnalyticsTab() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Analytics</h2>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Users" value="24" change="+12%" trend="up" />
        <StatCard title="Active Users (24h)" value="18" change="+8%" trend="up" />
        <StatCard title="Total Requests" value="12,345" change="+12%" trend="up" />
        <StatCard title="Revenue" value="$2,450" change="+5%" trend="up" />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Revenue Over Time">
          <div className="h-64 flex items-end justify-around p-4">
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, i) => (
              <div key={day} className="flex flex-col items-center gap-1">
                <div 
                  className="w-8 bg-primary-500 rounded-t transition-all hover:bg-primary-600"
                  style={{ height: `${[20, 45, 30, 55, 40, 60, 35][i]}%` }}
                />
                <span className="text-xs text-gray-500">{day}</span>
              </div>
            ))}
          </div>
        </Card>
        
        <Card title="Users by Plan">
          <div className="space-y-3">
            {[
              { plan: 'Free', users: '120', color: 'bg-gray-500' },
              { plan: 'Starter', users: '45', color: 'bg-blue-500' },
              { plan: 'Developer', users: '22', color: 'bg-green-500' },
              { plan: 'Professional', users: '8', color: 'bg-purple-500' },
              { plan: 'Enterprise', users: '3', color: 'bg-yellow-500' },
            ].map((item) => (
              <div key={item.plan} className="flex items-center justify-between">
                <span className="text-sm font-medium">{item.plan}</span>
                <div className="flex items-center gap-2">
                  <div className={`w-24 h-2 rounded-full bg-gray-200 dark:bg-gray-700 overflow-hidden`}>
                    <div className={`h-full ${item.color} rounded-full`} style={{ width: '80%' }} />
                  </div>
                  <span className="text-sm text-gray-500">{item.users}</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
