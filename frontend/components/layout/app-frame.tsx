"use client"

import type { ReactNode } from "react"
import { usePathname } from "next/navigation"
import { ToastProvider, ToastViewport } from "@/components/ui/toast"
import { Navbar } from "@/components/layout/navbar"
import { Sidebar } from "@/components/layout/sidebar"

export function AppFrame({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "/"
  const isAuthPage = pathname === "/login" || pathname === "/register"

  return (
    <ToastProvider>
      <ToastViewport />
      {isAuthPage ? (
        children
      ) : (
        <div className="min-h-screen bg-background">
          <Sidebar />
          <div className="min-h-screen md:pl-64">
            <Navbar />
            <main className="mx-auto w-full max-w-[1680px] px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
              {children}
            </main>
          </div>
        </div>
      )}
    </ToastProvider>
  )
}
