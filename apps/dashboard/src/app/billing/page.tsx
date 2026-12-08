'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { AppShell, DashboardTab } from '@/components/AppShell'
import { BillingDashboard } from '@/components/BillingDashboard'
import { Providers } from '../providers'
import { getStoredUser } from '@/lib/auth'

/** /billing renders inside the same app shell as the home page
 *  (sidebar + header + dark page background) — previously it rendered
 *  the billing component alone on a white page. */
export default function BillingPage() {
  const router = useRouter()
  // Read the stored user in an effect, not in a useState initializer:
  // the initializer runs during SSR too (where localStorage does not
  // exist), which made the first client render differ from the server
  // HTML (React hydration mismatch).
  const [userEmail, setUserEmail] = useState<string | undefined>(undefined)
  useEffect(() => {
    const u = getStoredUser()
    if (u?.email) setUserEmail(u.email)
  }, [])

  return (
    <Providers>
      <AppShell
        activeTab="billing"
        userEmail={userEmail}
        onTabChange={(tab: DashboardTab) => {
          if (tab !== 'billing') router.push('/')
        }}
      >
        <BillingDashboard />
      </AppShell>
    </Providers>
  )
}
