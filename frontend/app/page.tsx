import { redirect } from "next/navigation"
import { authService } from "@/lib/auth"

export default function RootPage() {
  if (typeof window === "undefined") {
    return <div className="flex h-screen items-center justify-center">Loading...</div>
  }
  if (authService.isAuthenticated()) {
    redirect("/dashboard")
  }
  redirect("/login")
}
