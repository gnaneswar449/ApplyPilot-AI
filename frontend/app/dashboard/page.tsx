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
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-muted-foreground">Your career automation workspace</p>
        </div>
        <Link href="/inbox" className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 text-sm font-medium">
          View All Opportunities
        </Link>
      </div>

      {error && (
        <div className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive border border-destructive/20">
          {error}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        <Card className="p-5">
          <CardHeader className="flex flex-row items-center justify-between py-0">
            <div>
              <CardTitle className="text-sm font-medium">Opportunities Discovered</CardTitle>
              <CardDescription className="text-xs">Real-time count</CardDescription>
            </div>
            <Activity className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{opportunityTotal}</div>
          </CardContent>
        </Card>
        <Card className="p-5">
          <CardHeader className="flex flex-row items-center justify-between py-0">
            <div>
              <CardTitle className="text-sm font-medium">High Match</CardTitle>
              <CardDescription className="text-xs">≥ 80% match</CardDescription>
            </div>
            <TrendingUp className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {opportunities.filter((o) => (o.match_score || 0) >= 80).length}
            </div>
          </CardContent>
        </Card>
        <Card className="p-5">
          <CardHeader className="flex flex-row items-center justify-between py-0">
            <div>
              <CardTitle className="text-sm font-medium">Applications Active</CardTitle>
              <CardDescription className="text-xs">Tracked applications</CardDescription>
            </div>
            <Briefcase className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{applications.filter((application) => ["submitted", "interview"].includes(application.status)).length}</div>
          </CardContent>
        </Card>
        <Card className="p-5">
          <CardHeader className="flex flex-row items-center justify-between py-0">
            <div>
              <CardTitle className="text-sm font-medium">Latest ATS Score</CardTitle>
              <CardDescription className="text-xs">{atsRole || "Tailored resume"}</CardDescription>
            </div>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <Link href="/resume-studio/review" className="text-2xl font-bold hover:text-primary">{atsScore == null ? "—" : `${atsScore}/100`}</Link>
          </CardContent>
        </Card>
        <Card className="p-5">
          <CardHeader className="flex flex-row items-center justify-between py-0">
            <div>
              <CardTitle className="text-sm font-medium">Unread Notifications</CardTitle>
              <CardDescription className="text-xs">Reminders and digests</CardDescription>
            </div>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <Link href="/notifications" className="text-2xl font-bold hover:text-primary">{unreadCount}</Link>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4" /> Recommended Opportunities
          </CardTitle>
          <CardDescription>Top matches from public sources and imported job alerts</CardDescription>
        </CardHeader>
        <CardContent>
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

