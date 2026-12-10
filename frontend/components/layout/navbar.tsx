"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import {
  Menu,
  LayoutDashboard,
  Inbox,
  FileText,
  Mail,
  Briefcase,
  BarChart3,
  UserCircle,
  Settings,
  LogOut,
  ChevronRight,
  Bell,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { authService } from "@/lib/auth"
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem } from "@/components/ui/dropdown-menu"
import { api } from "@/lib/api"

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/inbox", label: "Opportunity Inbox", icon: Inbox },
  { href: "/resume-studio", label: "Resume Studio", icon: FileText },
  { href: "/applications", label: "Applications", icon: Briefcase },
  { href: "/insights", label: "Career Insights", icon: BarChart3 },
  { href: "/profile", label: "Profile", icon: UserCircle },
  { href: "/integrations", label: "Integrations", icon: Mail },
  { href: "/settings", label: "Settings", icon: Settings },
]

export function Navbar() {
  const [unreadCount, setUnreadCount] = useState(0)
  const pathname = usePathname()
  const router = useRouter()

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

  const handleLogout = async () => {
    await authService.logout()
    router.push("/login")
  }

  return (
    <nav className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="flex flex-1 items-center justify-between px-6 py-3 bg-background border-b">
        <div className="flex items-center gap-4">
          <Link href="/" className="flex items-center gap-2">
            <span className="text-xl font-bold tracking-tighter text-primary">
              ApplyPilot
            </span>
            <span className="text-xs font-medium text-muted-foreground uppercase tracking-widest">AI</span>
          </Link>
        </div>

        <div className="hidden md:flex items-center gap-6 text-sm font-medium">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const active = pathname === item.href
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  active
                    ? "bg-accent text-accent-foreground"
                    : "text-foreground hover:bg-accent hover:text-accent-foreground"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span className={active ? "font-semibold" : ""}>{item.label}</span>
              </Link>
            )
          })}
        </div>

        <div className="flex items-center gap-4">
          <Button
            variant="outline"
            size="sm"
            asChild
            className="hidden md:block flex items-center gap-2"
          >
            <Link href="/notifications" className="relative flex items-center gap-2">
              <Bell className="h-4 w-4" /> Notifications
              {unreadCount > 0 && <span className="inline-flex min-w-5 h-5 items-center justify-center rounded-full bg-primary px-1 text-[10px] text-primary-foreground">{unreadCount > 99 ? "99+" : unreadCount}</span>}
            </Link>
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" className="md:hidden">
                <Menu className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem asChild><Link href="/notifications"><Bell className="h-4 w-4 mr-2" /> Notifications {unreadCount > 0 ? `(${unreadCount})` : ""}</Link></DropdownMenuItem>
              <DropdownMenuItem onClick={handleLogout}><LogOut className="h-4 w-4 mr-2" /> Sign out</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

    </nav>
  )
}

export default Navbar
