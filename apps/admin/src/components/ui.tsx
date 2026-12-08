'use client'

import { ReactNode, forwardRef } from 'react'
import { cn } from '@/lib/utils'
import { ChevronRight, ChevronLeft, Menu, X, Key, BarChart3, Play, CreditCard, Settings, LogOut, Plus, Copy, Trash2, Eye, EyeOff, Edit, Users, Box, Activity, Server, Shield } from 'lucide-react'

// Layout Components
export function Layout({ 
  children, 
  sidebarOpen, 
  onSidebarToggle 
}: { 
  children: ReactNode
  sidebarOpen: boolean
  onSidebarToggle: () => void
}) {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-dark-bg">
      <div className={cn(
        "transition-all duration-300",
        sidebarOpen ? "lg:pl-64" : "lg:pl-16"
      )}>
        <main className="p-6">{children}</main>
      </div>
    </div>
  )
}

export function Sidebar({ open, activeTab, onTabChange, onClose }: { open: boolean; activeTab: string; onTabChange: (tab: string) => void; onClose?: () => void }) {
  const go = (tab: string) => {
    onTabChange(tab)
    if (typeof window !== 'undefined' && window.innerWidth < 1024) onClose?.()
  }
  const navItems = [
    { id: 'users', label: 'Users', icon: Users },
    { id: 'plans', label: 'Plans', icon: CreditCard },
    { id: 'providers', label: 'Providers', icon: Server },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  ]

  return (
    <>
      {open && (
        <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={onClose} aria-hidden="true" />
      )}
    <aside className={cn(
      "fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-dark-card border-r border-gray-200 dark:border-dark-border transition-all duration-300",
      open ? "translate-x-0" : "-translate-x-full lg:translate-x-0",
      !open && "lg:w-16"
    )}>
      <div className="flex h-16 items-center justify-between px-4 border-b border-gray-200 dark:border-dark-border">
        {open && (
          <h1 className="text-xl font-bold text-primary-600 dark:text-primary-400">
            Admin Panel
          </h1>
        )}
        {!open && (
          <span className="text-2xl font-bold text-primary-600 dark:text-primary-400">QG</span>
        )}
      </div>
      
      <nav className="flex-1 px-3 py-4 space-y-1" aria-label="Main navigation">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => go(item.id)}
            className={cn(
              "w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              activeTab === item.id
                ? "bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400"
                : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white",
              !open && "justify-center px-2"
            )}
            title={open ? undefined : item.label}
          >
            <item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
            {open && <span>{item.label}</span>}
          </button>
        ))}
      </nav>
      
      <div className="p-3 border-t border-gray-200 dark:border-dark-border">
        {open ? (
          <div className="space-y-2">
            <button className={cn("w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
              <Settings className="h-5 w-5" />
              <span>Settings</span>
            </button>
            <button className={cn("w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20")}>
              <LogOut className="h-5 w-5" />
              <span>Sign Out</span>
            </button>
          </div>
        ) : (
          <button className="w-full flex justify-center p-2 rounded-lg text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800" title="Settings">
            <Settings className="h-5 w-5" />
          </button>
        )}
      </div>
    </aside>
    </>
  )
}

export function Header({ onMenuClick }: { onMenuClick: () => void }) {
  return (
    <header className="sticky top-0 z-40 h-16 bg-white/80 dark:bg-dark-card/80 backdrop-blur-sm border-b border-gray-200 dark:border-dark-border">
      <div className="flex h-full items-center justify-between px-4 sm:px-6">
        <button
          onClick={onMenuClick}
          className="lg:hidden p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800"
          aria-label="Toggle sidebar"
        >
          <Menu className="h-6 w-6" />
        </button>
        
        <div className="flex-1 lg:flex-none" />
        
        <div className="flex items-center gap-4">
          <div className="hidden sm:block w-64">
            <div className="relative">
              <input
                type="search"
                placeholder="Search..."
                className="w-full pl-10 pr-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 border-0 rounded-full text-gray-900 dark:text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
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
                <span className="text-xs font-medium text-gray-700 dark:text-gray-300">admin@quantum.io</span>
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

export function Content({ children }: { children: ReactNode }) {
  return <div className="max-w-7xl mx-auto">{children}</div>
}

export function Card({ title, children, className = "" }: { title?: string; children: ReactNode; className?: string }) {
  return (
    <div className={cn("bg-white dark:bg-dark-card rounded-xl border border-gray-200 dark:border-dark-border shadow-sm", className)}>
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
  // is an improvement (green). Pass `good` explicitly where known.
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
          <div className={cn("shrink-0 pt-1 text-sm font-medium", isGood ? "text-green-600" : "text-red-600")}>
            {trend === 'up' ? '↑' : '↓'} {change}
          </div>
        )}
      </div>
    </Card>
  )
}

// Utility Components

const btnPrimary = "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
const btnSecondary = "inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
const input = "w-full px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"

function Button({ className = "", children, ...props }: any) {
  return <button className={cn(btnPrimary, className)} {...props}>{children}</button>
}
Button.secondary = function ButtonSecondary({ className = "", children, ...props }: any) {
  return <button className={cn(btnSecondary, className)} {...props}>{children}</button>
}

function Textarea({ className = "", ...props }: any) {
  return <textarea className={cn(input, className)} {...props} />
}

function Select({ className = "", children, ...props }: any) {
  return <select className={cn(input, className)} {...props}>{children}</select>
}
