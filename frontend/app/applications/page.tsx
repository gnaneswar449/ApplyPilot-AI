"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { BriefcaseBusiness, ExternalLink, Loader2 } from "lucide-react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

type Application = { id: string; title: string; company: string; status: string; created_at: string; submitted_at: string | null; application_url: string | null }
const statusTone: Record<string, "default" | "secondary" | "outline" | "destructive"> = { draft: "outline", approved: "secondary", submitted: "default", interview: "default", rejected: "destructive", withdrawn: "secondary" }

export default function ApplicationsPage() {
  const [items, setItems] = useState<Application[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [updating, setUpdating] = useState("")
  async function load() {
    try { const response = await api.get<Application[]>("/applications/"); setItems(response.data) }
    catch (err: any) { setError(err.response?.data?.detail || "Could not load your applications.") }
    finally { setLoading(false) }
  }
  useEffect(() => {
    let active = true
    api.get<Application[]>("/applications/").then(response => {
      if (active) { setItems(response.data); setError("") }
    }).catch(err => {
      if (active) setError(err.response?.data?.detail || "Could not load your applications.")
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function setStatus(id: string, status: string) {
    if (status === "submitted" && !window.confirm("Confirm that you submitted this application on the employer's site?")) return
    setUpdating(id); setError("")
    try { await api.patch(`/applications/${id}/status`, { status }); await load() }
    catch (err: any) { setError(err.response?.data?.detail || "Could not update application status.") }
    finally { setUpdating("") }
  }

  return <main className="mx-auto max-w-6xl space-y-6">
    <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end"><div><p className="mb-1 text-sm font-medium text-primary">YOUR APPLICATION PIPELINE</p><h1 className="text-3xl font-semibold tracking-tight">Applications</h1><p className="mt-2 text-muted-foreground">Prepare a packet, approve it, then record application outcomes.</p></div><Button asChild><Link href="/inbox">Find opportunities</Link></Button></header>
    {error && <div role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}
    <Card><CardHeader><CardTitle className="flex items-center gap-2"><BriefcaseBusiness className="h-5 w-5"/>Application tracker</CardTitle><CardDescription>{items.length} saved {items.length === 1 ? "application" : "applications"}</CardDescription></CardHeader><CardContent>
      {loading ? <div className="flex items-center gap-2 py-8 text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin"/>Loading applications…</div> : items.length === 0 ? <div className="py-12 text-center"><p className="font-medium">Your tracker is ready.</p><p className="mt-1 text-sm text-muted-foreground">Prepare a packet from an opportunity to start tracking.</p></div> : <div className="divide-y">{items.map(item => <article key={item.id} className="flex flex-col justify-between gap-4 py-4 sm:flex-row sm:items-center"><div className="min-w-0"><Link href={`/applications/${item.id}`} className="font-medium text-primary underline-offset-4 hover:underline">{item.title}</Link><p className="text-sm text-muted-foreground">{item.company}{item.submitted_at ? ` · submitted ${new Date(item.submitted_at).toLocaleDateString()}` : ` · created ${new Date(item.created_at).toLocaleDateString()}`}</p></div><div className="flex items-center gap-3"><Badge variant={statusTone[item.status] || "outline"}>{item.status}</Badge>{item.status === "approved" && item.application_url && <><a href={item.application_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-xs text-primary underline">Open employer site <ExternalLink className="h-3 w-3"/></a><Button size="sm" variant="outline" onClick={() => setStatus(item.id, "submitted")} disabled={updating === item.id}>Mark submitted</Button></>}{item.status === "approved" && !item.application_url && <button type="button" onClick={() => setStatus(item.id, "withdrawn")} disabled={updating === item.id} className="text-xs text-muted-foreground underline">Withdraw</button>}{["submitted", "interview"].includes(item.status) && <select aria-label={`Update ${item.title} status`} defaultValue="" disabled={updating === item.id} onChange={event => event.target.value && setStatus(item.id, event.target.value)} className="h-9 rounded-md border bg-background px-2 text-xs"><option value="" disabled>Update status</option>{item.status === "submitted" && <option value="interview">Interview</option>}<option value="rejected">Rejected</option><option value="withdrawn">Withdrawn</option></select>}</div></article>)}</div>}
    </CardContent></Card>
  </main>
}
