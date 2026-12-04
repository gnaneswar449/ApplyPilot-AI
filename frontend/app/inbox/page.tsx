"use client"

import { useEffect, useState } from "react"
import { api } from "@/lib/api"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Activity, AlertCircle, CheckCircle2 } from "lucide-react"
import Link from "next/link"

export default function InboxPage() {
  const [opportunities, setOpportunities] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const res = await api.get("/opportunities/?limit=20")
        if (!cancelled) setOpportunities(res.data || [])
      } catch (err: any) {
        if (!cancelled) setError("Unable to load opportunities.")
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
        <h1 className="text-2xl font-semibold">Opportunity Inbox</h1>
        <Card className="p-6">
          <CardHeader>
            <CardTitle>Loading opportunities</CardTitle>
          </CardHeader>
          <CardContent>
            <Skeleton className="h-6 w-48" /><Skeleton className="h-6 w-32" />
            <Skeleton className="h-6 w-40" />
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Opportunity Inbox</h1>
          <p className="text-muted-foreground">
            All collected opportunities from your connected sources
          </p>
        </div>
        <Link
          href="/resume-studio"
          className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 text-sm font-medium"
        >
          Create Resume
        </Link>
      </div>

      {error && (
        <div className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive border border-destructive/20">
          {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4" /> Opportunities
          </CardTitle>
          <CardDescription>
            {opportunities.length} {opportunities.length === 1 ? "opportunity" : "opportunities"} found
          </CardDescription>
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
                  <TableHead className="w-32">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {opportunities.map((opp) => (
                  <TableRow key={opp.id}>
                    <TableCell className="font-medium">{opp.title}</TableCell>
                    <TableCell>{opp.company}</TableCell>
                    <TableCell>{opp.location}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-xs">
                        {opp.source_platform}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right font-medium">
                      {opp.match_score != null ? `${opp.match_score}%` : "—"}
                    </TableCell>
                    <TableCell>
                      <Link
                        href={opp.original_application_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs text-primary underline underline-offset-4 hover:decoration-primary"
                      >
                        View
                      </Link>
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
