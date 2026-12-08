'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Layout, Sidebar, Header, Content } from './ui'
import { clearAuth } from '@/lib/auth'

export type DashboardTab =
  | 'overview'
  | 'keys'
  | 'usage'
  | 'playground'
  | 'billing'

/** The shared app shell: sidebar + header + content area. Owns the
 *  sidebar open/closed state so every route renders the same shell. */
export function AppShell({
  activeTab,
  onTabChange,
  userEmail,
  children,
}: {
  activeTab: DashboardTab
  onTabChange: (tab: DashboardTab) => void
  userEmail?: string
  children: React.ReactNode
}) {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  // On small screens the sidebar starts closed (off-canvas drawer).
  // Done in an effect so SSR and the first client render match.
  useEffect(() => {
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setSidebarOpen(false)
    }
  }, [])
  const router = useRouter()

  const handleSignOut = () => {
    clearAuth()
    router.push('/login')
  }

  return (
    <Layout
      sidebarOpen={sidebarOpen}
      onSidebarToggle={() => setSidebarOpen(!sidebarOpen)}
    >
      <Sidebar
        open={sidebarOpen}
        activeTab={activeTab}
        onTabChange={(t) => onTabChange(t as DashboardTab)}
        onClose={() => setSidebarOpen(false)}
        onSignOut={handleSignOut}
      />
      <Header
        onMenuClick={() => setSidebarOpen(!sidebarOpen)}
        userEmail={userEmail}
      />
      <Content>{children}</Content>
    </Layout>
  )
}
