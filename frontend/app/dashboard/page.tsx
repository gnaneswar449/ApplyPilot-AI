"use client"

import { useEffect, useState } from "react"
import { api } from "@/lib/api"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Activity, TrendingUp, Briefcase, AlertCircle } from "lucide-react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"

export default function DashboardPage() {
  const [opportunities, setOpportunities] = useState<any[]>([])
  const [opportunityTotal, setOpportunityTotal] = useState(0)
  const [applications, setApplications] = useState<any[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [atsScore, setAtsScore] = useState<number | null>(null)
  const [atsRole, setAtsRole] = useState("")
  const [preparingId, setPreparingId] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const router = useRouter()

  async function tailorAndPrepare(opportunityId: string) {
    setPreparingId(opportunityId)
    setError("")
    try {
      const response = await api.post<{ id: string }>("/applications/", { opportunity_id: opportunityId })
      router.push(`/applications/${response.data.id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not tailor the resume and prepare this application.")
    } finally { setPreparingId("") }
  }

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const [oppsRes, appsRes, unreadRes, versionsRes] = await Promise.all([
          api.get("/opportunities/?limit=5&sort=match"), api.get("/applications/"), api.get("/notifications/unread-count"), api.get("/resumes/versions").catch(() => ({ data: [] })),
        ])
        if (!cancelled) {
          setOpportunities(oppsRes.data.items || [])
          setOpportunityTotal(oppsRes.data.total || 0)
          setApplications(appsRes.data || [])
          setUnreadCount(unreadRes.data.count || 0)
          const latestVersion = versionsRes.data?.[0]
          setAtsScore(latestVersion?.content?.ats_analysis?.score ?? null)
          setAtsRole(latestVersion?.content?.target_role || "")
        }
      } catch (err: any) {
        if (!cancelled) setError("Unable to load dashboard data.")
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    load()
    return () => { cancelled = true }
  }, [])

  if (loading) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          {[0, 1, 2, 3, 4].map((i) => (
            <Card key={i} className="p-4">
              <Skeleton className="h-10 w-32" /><Skeleton className="mt-2 h-8 w-20" />
            </Card>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-blue-600">Workspace overview</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">Your career workspace</h1>
          <p className="mt-1 text-sm text-muted-foreground">A clear view of the roles, applications, and next steps on your radar.</p>
        </div>
        <Link href="/inbox" className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground shadow-sm transition-colors hover:bg-primary/90">
          <Activity className="h-4 w-4" /> Browse opportunities
        </Link>
      </div>

      {opportunities.length === 0 && (
        <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-950 via-slate-900 to-blue-950 p-6 text-white shadow-sm sm:p-8">
          <div className="pointer-events-none absolute -right-10 -top-24 h-64 w-64 rounded-full border border-blue-300/10" />
          <div className="pointer-events-none absolute -right-2 -top-16 h-48 w-48 rounded-full border border-blue-300/10" />
          <div className="relative max-w-3xl">
            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-blue-200">A good place to begin</p>
            <h2 className="mt-3 text-xl font-semibold tracking-tight sm:text-2xl">Give ApplyPilot a clearer picture of your next move.</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">Add your skills and role preferences, then connect job-alert sources. Relevant opportunities will appear here for you to review.</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link href="/profile" className="inline-flex h-9 items-center rounded-lg bg-white px-3.5 text-xs font-semibold text-slate-900 transition-colors hover:bg-blue-50">Complete career profile</Link>
              <Link href="/integrations" className="inline-flex h-9 items-center rounded-lg border border-white/20 px-3.5 text-xs font-semibold text-white transition-colors hover:bg-white/10">Connect sources</Link>
            </div>
          </div>
        </section>
      )}

      {error && (
        <div className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive border border-destructive/20">
          {error}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <Card className="overflow-hidden rounded-2xl transition-shadow hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between gap-3 px-5 pb-3 pt-5">
            <div>
              <CardTitle className="text-xs font-semibold text-muted-foreground">Opportunities discovered</CardTitle>
              <CardDescription className="mt-1 text-xs">Across your selected sources</CardDescription>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300"><Activity className="h-4 w-4" /></span>
          </CardHeader>
          <CardContent className="px-5 pb-5 pt-0">
            <div className="text-3xl font-semibold tracking-tight">{opportunityTotal}</div>
          </CardContent>
        </Card>
        <Card className="overflow-hidden rounded-2xl transition-shadow hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between gap-3 px-5 pb-3 pt-5">
            <div>
              <CardTitle className="text-xs font-semibold text-muted-foreground">High match</CardTitle>
              <CardDescription className="mt-1 text-xs">80%+ in latest matches</CardDescription>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300"><TrendingUp className="h-4 w-4" /></span>
          </CardHeader>
          <CardContent className="px-5 pb-5 pt-0">
            <div className="text-3xl font-semibold tracking-tight">
              {opportunities.filter((o) => (o.match_score || 0) >= 80).length}
            </div>
          </CardContent>
        </Card>
        <Card className="overflow-hidden rounded-2xl transition-shadow hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between gap-3 px-5 pb-3 pt-5">
            <div>
              <CardTitle className="text-xs font-semibold text-muted-foreground">Active applications</CardTitle>
              <CardDescription className="mt-1 text-xs">Submitted or interviewing</CardDescription>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"><Briefcase className="h-4 w-4" /></span>
          </CardHeader>
          <CardContent className="px-5 pb-5 pt-0">
            <div className="text-3xl font-semibold tracking-tight">{applications.filter((application) => ["submitted", "interview"].includes(application.status)).length}</div>
          </CardContent>
        </Card>
        <Card className="overflow-hidden rounded-2xl transition-shadow hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between gap-3 px-5 pb-3 pt-5">
            <div>
              <CardTitle className="text-xs font-semibold text-muted-foreground">Latest ATS score</CardTitle>
              <CardDescription className="mt-1 truncate text-xs">{atsRole || "Tailored resume"}</CardDescription>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-50 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300"><Activity className="h-4 w-4" /></span>
          </CardHeader>
          <CardContent className="px-5 pb-5 pt-0">
            <Link href="/resume-studio/review" className="text-3xl font-semibold tracking-tight hover:text-primary">{atsScore == null ? "—" : `${atsScore}/100`}</Link>
          </CardContent>
        </Card>
        <Card className="overflow-hidden rounded-2xl transition-shadow hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between gap-3 px-5 pb-3 pt-5">
            <div>
              <CardTitle className="text-xs font-semibold text-muted-foreground">Unread notifications</CardTitle>
              <CardDescription className="mt-1 text-xs">Reminders and digests</CardDescription>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300"><Activity className="h-4 w-4" /></span>
          </CardHeader>
          <CardContent className="px-5 pb-5 pt-0">
            <Link href="/notifications" className="text-3xl font-semibold tracking-tight hover:text-primary">{unreadCount}</Link>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4" /> Recommended Opportunities
          </CardTitle>
          <CardDescription>Top matches from public sources and imported job alerts</CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          {opportunities.length === 0 ? (
            <div className="text-center py-10 text-muted-foreground">
              <AlertCircle className="mx-auto h-8 w-8 mb-2 opacity-50" />
              <p className="text-sm">No opportunities yet.</p>
              <p className="text-xs mt-1">
                Connect a source or import job-alert emails to begin discovering opportunities.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Title</TableHead>
                  <TableHead>Company</TableHead>
                  <TableHead>Location</TableHead>
                  <TableHead>Source</TableHead>
                  <TableHead className="text-right">Match</TableHead>
                  <TableHead className="w-24">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {opportunities.map((opp) => (
                  <TableRow key={opp.id}>
                    <TableCell className="font-medium">{opp.title}</TableCell>
                    <TableCell>{opp.company}</TableCell>
                    <TableCell>{opp.location}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-xs">{opp.source_platform}</Badge>
                    </TableCell>
                    <TableCell className="text-right font-medium">
                      {opp.match_score != null ? `${opp.match_score}%` : "—"}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-3"><Link href={opp.original_application_url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary underline underline-offset-4 hover:decoration-primary">Source</Link><Button size="sm" onClick={() => tailorAndPrepare(opp.id)} disabled={!!preparingId}>{preparingId === opp.id ? "Preparing…" : "Tailor & prepare"}</Button></div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

