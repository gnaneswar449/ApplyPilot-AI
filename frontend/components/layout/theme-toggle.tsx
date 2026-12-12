"use client"

import { useEffect } from "react"
import { Moon, Sun } from "lucide-react"
import { Button } from "@/components/ui/button"

export function ThemeToggle() {
  useEffect(() => {
    document.documentElement.classList.toggle("dark", window.localStorage.getItem("applypilot-theme") === "dark")
  }, [])

  function toggleTheme() {
    const dark = !document.documentElement.classList.contains("dark")
    window.localStorage.setItem("applypilot-theme", dark ? "dark" : "light")
    document.documentElement.classList.toggle("dark", dark)
  }

  return (
    <Button variant="ghost" size="icon" onClick={toggleTheme} aria-label="Toggle color theme">
      <Moon className="h-4 w-4 dark:hidden" aria-hidden="true" />
      <Sun className="hidden h-4 w-4 dark:block" aria-hidden="true" />
    </Button>
  )
}
