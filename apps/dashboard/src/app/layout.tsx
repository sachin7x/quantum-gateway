import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'Quantum Gateway Dashboard',
  icons: { icon: '/favicon.svg' },
  description: 'Multi-provider AI inference platform',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning className="dark">
      <body className={`${inter.className} bg-gray-50 dark:bg-dark-bg text-gray-900 dark:text-white`}>
        {children}
      </body>
    </html>
  )
}
