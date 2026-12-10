"use client"

import { X } from "lucide-react"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"
import { Button } from "@/components/ui/button"

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/inbox", label: "Opportunity Inbox" },
  { href: "/resume-studio", label: "Resume Studio" },
  { href: "/applications", label: "Applications" },
  { href: "/insights", label: "Career Insights" },
  { href: "/profile", label: "Profile" },
  { href: "/integrations", label: "Integrations" },
  { href: "/settings", label: "Settings" },
]

export function Sidebar() {
  const [open, setOpen] = useState(false)
  const isMobile = typeof window !== "undefined" && window.innerWidth < 768

  useEffect(() => {
    const handleResize = () => setOpen(window.innerWidth >= 768)
    window.addEventListener("resize", handleResize)
    return () => window.removeEventListener("resize", handleResize)
  }, [])

  if (isMobile) {
    return (
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetTrigger asChild>
          <Button variant="outline" size="sm" className="hidden sm:block">
            Menu
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="w-72 p-0">
          <nav className="p-4 space-y-1">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="flex items-center gap-2 px-3 py-2 text-sm rounded-lg hover:bg-accent"
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </SheetContent>
      </Sheet>
    )
  }

  return (
    <aside className="hidden md:flex flex-col w-64 border-r bg-background">
      <nav className="flex-1 flex-col p-4 space-y-1">
        {NAV_ITEMS.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="flex items-center gap-3 px-3 py-2 text-sm rounded-lg hover:bg-accent transition-colors"
          >
            {item.label}
          </Link>
        ))}
      </nav>
    </aside>
  )
}
