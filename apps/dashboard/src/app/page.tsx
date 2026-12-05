'use client'

import { Dashboard } from '@/components/Dashboard'
import { Providers } from './providers'

export const dynamic = 'force-dynamic'

export default function Home() {
  return (
    <Providers>
      <Dashboard />
    </Providers>
  )
}
