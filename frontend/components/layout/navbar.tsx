"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import { Bell, ChevronDown, LogOut, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { api } from "@/lib/api"
import { authService } from "@/lib/auth"
import { ThemeToggle } from "@/components/layout/theme-toggle"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

const PAGE_LABELS: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/inbox": "Opportunity inbox",
  "/applications": "Applications",
  "/resume-studio": "Resume studio",
  "/insights": "Career insights",
  "/integrations": "Email & sources",
  "/notifications": "Notifications",
  "/profile": "Career profile",
}

export function Navbar() {
  const [unreadCount, setUnreadCount] = useState(0)
  const [accountName, setAccountName] = useState("My account")
  const [accountInitials, setAccountInitials] = useState("U")
  const pathname = usePathname() ?? "/dashboard"
  const router = useRouter()
  const pageLabel = Object.entries(PAGE_LABELS)
    .sort(([a], [b]) => b.length - a.length)
    .find(([path]) => pathname === path || pathname.startsWith(`${path}/`))?.[1] ?? "Workspace"

  useEffect(() => {
    let cancelled = false
    const loadCount = async () => {
      if (!localStorage.getItem("access_token")) return
      try {
        const response = await api.get("/notifications/unread-count")
        if (!cancelled) setUnreadCount(response.data.count || 0)
      } catch {
        if (!cancelled) setUnreadCount(0)
      }
    }
    loadCount()
    const interval = window.setInterval(loadCount, 60_000)
    return () => { cancelled = true; window.clearInterval(interval) }
  }, [pathname])

  useEffect(() => {
    let cancelled = false
    const loadAccount = async () => {
      if (!localStorage.getItem("access_token")) return
      try {
        const { data } = await api.get("/users/me")
        if (cancelled) return
        const name = typeof data.full_name === "string" ? data.full_name.trim() : ""
        const email = typeof data.email === "string" ? data.email.trim() : ""
        const label = name || email.split("@")[0] || "My account"
        const initials = name
          ? name.split(/\s+/).slice(0, 2).map((part: string) => part[0]).join("").toUpperCase()
          : (email.split("@")[0].slice(0, 2) || "U").toUpperCase()
        setAccountName(label)
        setAccountInitials(initials)
      } catch {
        if (!cancelled) {
          setAccountName("My account")
          setAccountInitials("U")
        }
      }
    }
    void loadAccount()
    window.addEventListener("applypilot:profile-updated", loadAccount)
    return () => {
      cancelled = true
      window.removeEventListener("applypilot:profile-updated", loadAccount)
    }
  }, [pathname])

  async function handleLogout() {
    await authService.logout().catch(() => undefined)
    router.replace("/login")
  }

  return (
    <header className="sticky top-0 z-30 border-b border-border/80 bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/85">
      <div className="flex h-16 items-center justify-between gap-3 pl-16 pr-4 sm:pr-6 md:pl-6">
        <div className="min-w-0">
          <div className="hidden items-center gap-2 text-xs text-muted-foreground sm:flex">
            <span>Workspace</span><span aria-hidden="true">/</span>
            <span className="font-medium text-foreground">{pageLabel}</span>
          </div>
          <p className="truncate text-sm font-semibold text-foreground sm:hidden">{pageLabel}</p>
        </div>

        <div className="flex items-center gap-1.5 sm:gap-2">
          <Link href="/inbox" className="hidden h-9 items-center gap-2 rounded-lg border border-border bg-background px-3 text-xs text-muted-foreground transition-colors hover:border-blue-200 hover:text-foreground lg:flex" aria-label="Browse and search opportunities">
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Explore opportunities</span>
          </Link>
          <ThemeToggle />
          <Button variant="ghost" size="icon" asChild className="relative">
            <Link href="/notifications" aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ""}`}>
              <Bell className="h-4 w-4" aria-hidden="true" />
              {unreadCount > 0 && <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500 ring-2 ring-card" />}
            </Link>
          </Button>
          <Button variant="ghost" asChild className="h-10 gap-2 px-2.5">
            <Link href="/profile" aria-label="Open career profile" title="Open career profile">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-100 text-xs font-semibold text-blue-700 dark:bg-blue-500/20 dark:text-blue-200">{accountInitials}</span>
              <span className="hidden max-w-32 truncate text-xs font-medium sm:inline">{accountName}</span>
            </Link>
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Account options" className="h-9 w-8">
                <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" aria-hidden="true" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-52">
              <DropdownMenuItem onClick={handleLogout} className="text-rose-600 focus:text-rose-600">
                <LogOut className="mr-2 h-4 w-4" />Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  )
}

export default Navbar
