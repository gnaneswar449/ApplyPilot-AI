import type { ReactNode } from "react"
import Link from "next/link"
import { ArrowUpRight, Check, Sparkles } from "lucide-react"

const highlights = [
  "Find relevant roles from trusted sources",
  "Tune your resume to each opportunity",
  "Review every application before it goes out",
]

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="auth-shell min-h-screen bg-white lg:grid lg:grid-cols-2">
      <section className="relative hidden min-h-screen overflow-hidden bg-slate-950 lg:flex lg:flex-col lg:justify-between lg:px-12 lg:py-10 xl:px-16">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(59,130,246,0.36),_transparent_48%),radial-gradient(ellipse_at_bottom_right,_rgba(14,165,233,0.18),_transparent_44%)]" />
        <div className="absolute inset-0 opacity-[0.14] [background-image:radial-gradient(rgba(255,255,255,0.75)_0.7px,transparent_0.7px)] [background-size:22px_22px]" />
        <div className="relative z-10">
          <Link href="/login" className="inline-flex items-center gap-3 text-white">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-500 shadow-lg shadow-blue-950/40">
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            </span>
            <span>
              <span className="block text-lg font-semibold tracking-tight">ApplyPilot</span>
              <span className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-blue-200">Career workspace</span>
            </span>
          </Link>
        </div>

        <div className="relative z-10 max-w-xl py-14">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-300/20 bg-blue-400/10 px-3 py-1.5 text-xs font-medium text-blue-100">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            A calmer way to find your next role
          </div>
          <h1 className="text-4xl font-semibold leading-[1.12] tracking-tight text-white xl:text-5xl">
            Make your next career move with a clearer plan.
          </h1>
          <p className="mt-5 max-w-lg text-base leading-7 text-slate-300">
            Bring opportunity discovery, resume tailoring, and application tracking into one focused workspace.
          </p>
          <ul className="mt-9 space-y-4">
            {highlights.map((highlight) => (
              <li key={highlight} className="flex items-center gap-3 text-sm text-slate-200">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-blue-400/15 text-blue-200">
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                {highlight}
              </li>
            ))}
          </ul>
        </div>

        <div className="relative z-10 flex items-center justify-between border-t border-white/10 pt-5 text-xs text-slate-400">
          <span>Thoughtful tools for your next move.</span>
          <ArrowUpRight className="h-4 w-4 text-slate-500" aria-hidden="true" />
        </div>
        <div className="pointer-events-none absolute -bottom-28 -right-24 h-80 w-80 rounded-full border border-blue-300/10" />
        <div className="pointer-events-none absolute -bottom-16 -right-12 h-56 w-56 rounded-full border border-blue-300/10" />
      </section>

      <main className="flex min-h-screen items-center justify-center px-5 py-10 sm:px-10 lg:px-14">
        <div className="w-full max-w-md">
          <Link href="/login" className="mb-9 inline-flex items-center gap-2.5 text-slate-900 lg:hidden">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Sparkles className="h-4 w-4" aria-hidden="true" />
            </span>
            <span className="font-semibold tracking-tight">ApplyPilot</span>
          </Link>
          {children}
        </div>
      </main>
    </div>
  )
}
