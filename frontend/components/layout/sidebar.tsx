"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { useState } from "react"
import {
  BarChart3,
  Bell,
  BriefcaseBusiness,
  FileText,
  Inbox,
  LayoutDashboard,
  Mail,
  Menu,
  Sparkles,
  UserRound,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"

const NAV_GROUPS = [
  {
    label: "Workspace",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { href: "/inbox", label: "Opportunity inbox", icon: Inbox },
      { href: "/applications", label: "Applications", icon: BriefcaseBusiness },
    ],
  },
  {
    label: "Career tools",
    items: [
      { href: "/resume-studio", label: "Resume studio", icon: FileText },
      { href: "/insights", label: "Career insights", icon: BarChart3 },
    ],
  },
  {
    label: "Connections",
    items: [
      { href: "/integrations", label: "Email & sources", icon: Mail },
      { href: "/notifications", label: "Notifications", icon: Bell },
    ],
  },
  {
    label: "Account",
    items: [{ href: "/profile", label: "Career profile", icon: UserRound }],
  },
]

function Brand() {
  return (
    <Link href="/dashboard" className="flex items-center gap-3 px-5 py-5" aria-label="ApplyPilot dashboard">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-md shadow-blue-900/15">
        <Sparkles className="h-5 w-5" aria-hidden="true" />
      </span>
      <span className="min-w-0">
        <span className="block text-base font-semibold tracking-tight text-foreground">ApplyPilot</span>
        <span className="block text-[10px] font-semibold uppercase tracking-[0.17em] text-muted-foreground">Career workspace</span>
      </span>
    </Link>
  )
}

function Navigation({ pathname, onNavigate }: { pathname: string; onNavigate?: () => void }) {
  return (
    <nav aria-label="Main navigation" className="space-y-6 px-3 py-2">
      {NAV_GROUPS.map((group) => (
        <section key={group.label}>
          <h2 className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-muted-foreground/80">
            {group.label}
          </h2>
          <div className="space-y-1">
            {group.items.map((item) => {
              const Icon = item.icon
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`)
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onNavigate}
                  aria-current={active ? "page" : undefined}
                  className={`group flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] font-medium transition-colors ${
                    active
                      ? "bg-blue-50 text-blue-700 shadow-sm dark:bg-blue-500/15 dark:text-blue-200"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
                  }`}
                >
                  <Icon className={`h-[17px] w-[17px] shrink-0 ${active ? "text-blue-600 dark:text-blue-300" : "text-slate-400 group-hover:text-slate-600 dark:text-slate-500"}`} aria-hidden="true" />
                  <span>{item.label}</span>
                  {active && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-blue-600 dark:bg-blue-300" />}
                </Link>
              )
            })}
          </div>
        </section>
      ))}
    </nav>
  )
}

function SidebarContents({ pathname, onNavigate }: { pathname: string; onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col bg-card">
      <div className="border-b border-border/80"><Brand /></div>
      <div className="min-h-0 flex-1 overflow-y-auto py-4">
        <Navigation pathname={pathname} onNavigate={onNavigate} />
      </div>
      <div className="border-t border-border/80 p-4">
        <div className="rounded-xl border border-blue-100 bg-gradient-to-br from-blue-50 to-white p-3.5 dark:border-blue-900/70 dark:from-blue-950/50 dark:to-slate-900">
          <p className="text-xs font-semibold text-slate-900 dark:text-slate-100">Better matches start with you</p>
          <p className="mt-1 text-[11px] leading-4 text-slate-500 dark:text-slate-400">Add your skills and role preferences to tune discovery.</p>
          <Link href="/profile" onClick={onNavigate} className="mt-3 inline-flex items-center text-xs font-semibold text-blue-700 hover:text-blue-800 dark:text-blue-300 dark:hover:text-blue-200">
            Update career profile <span className="ml-1" aria-hidden="true">→</span>
          </Link>
        </div>
      </div>
    </div>
  )
}

export function Sidebar() {
  const pathname = usePathname() ?? "/"
  const [open, setOpen] = useState(false)

  return (
    <>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetTrigger asChild>
          <Button variant="outline" size="icon" className="fixed left-3 top-3 z-50 h-10 w-10 border-slate-200 bg-white shadow-sm md:hidden" aria-label="Open navigation">
            <Menu className="h-4 w-4" />
          </Button>
        </SheetTrigger>
        <SheetContent side="left" aria-label="Main navigation" className="w-[290px] p-0">
          <SidebarContents pathname={pathname} onNavigate={() => setOpen(false)} />
        </SheetContent>
      </Sheet>
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 border-r border-border/80 bg-card md:flex">
        <SidebarContents pathname={pathname} />
      </aside>
    </>
  )
}
