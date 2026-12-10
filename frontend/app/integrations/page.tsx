"use client"

import { useEffect, useState } from "react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { AlertCircle, CheckCircle2, Mail, RefreshCw, Unplug } from "lucide-react"

type Provider = "gmail" | "outlook"
type Status = { enabled: boolean; providers: Record<Provider, boolean>; read_only: boolean; user_review_required_before_send?: boolean }
type Connection = { provider: Provider; email_address: string; connected_at: string; last_sync_at: string | null; can_send: boolean }
type Candidate = { id: string; provider: Provider; message_id: string; subject: string; title: string; company: string; location: string; description: string; application_url: string; posted_at: string | null; duplicate: boolean }
const providerInfo: Record<Provider, { label: string; detail: string }> = { gmail: { label: "Gmail", detail: "Google mailbox" }, outlook: { label: "Outlook", detail: "Microsoft mailbox" } }

export default function IntegrationsPage() {
  const [status, setStatus] = useState<Status | null>(null)
  const [connections, setConnections] = useState<Connection[]>([])
  const [candidates, setCandidates] = useState<Record<Provider, Candidate[]>>({ gmail: [], outlook: [] })
  const [counts, setCounts] = useState<Record<Provider, number>>({ gmail: 0, outlook: 0 })
  const [busy, setBusy] = useState("")
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")

  async function load() {
    try {
      const [settings, linked, pending] = await Promise.all([api.get<Status>("/integrations/email/status"), api.get<Connection[]>("/integrations/email/connections"), api.get<Candidate[]>("/integrations/email/candidates")])
      setError("")
      setStatus(settings.data); setConnections(linked.data)
      setCandidates({ gmail: pending.data.filter(item => item.provider === "gmail"), outlook: pending.data.filter(item => item.provider === "outlook") })
    } catch (err: any) { setError(err.response?.data?.detail || "Could not load connected accounts.") }
  }
  useEffect(() => {
    let active = true
    Promise.all([api.get<Status>("/integrations/email/status"), api.get<Connection[]>("/integrations/email/connections"), api.get<Candidate[]>("/integrations/email/candidates")]).then(([settings, linked, pending]) => {
      if (!active) return
      setStatus(settings.data); setConnections(linked.data)
      setCandidates({ gmail: pending.data.filter(item => item.provider === "gmail"), outlook: pending.data.filter(item => item.provider === "outlook") })
      setError("")
    }).catch(err => { if (active) setError(err.response?.data?.detail || "Could not load connected accounts.") })
    const params = new URLSearchParams(window.location.search)
    const provider = params.get("email_connected")
    const failedAuthorization = params.has("email_error")
    Promise.resolve().then(() => {
      if (!active) return
      if (provider) setNotice(`${providerInfo[provider as Provider]?.label || "Email"} connected successfully.`)
      if (failedAuthorization) setError("Email authorization was not completed. You can try connecting again.")
    })
    if (provider || params.has("email_error")) window.history.replaceState({}, "", window.location.pathname)
    return () => { active = false }
  }, [])

  async function connect(provider: Provider) {
    setBusy(provider); setError("")
    try { const response = await api.post<{ authorization_url: string }>(`/integrations/email/${provider}/connect`); window.location.assign(response.data.authorization_url) }
    catch (err: any) { setError(err.response?.data?.detail || `Could not connect ${providerInfo[provider].label}.`); setBusy("") }
  }

  async function enableSending(provider: Provider) {
    setBusy(`send-permission:${provider}`); setError("")
    try { const response = await api.post<{ authorization_url: string }>(`/integrations/email/${provider}/send-permission`); window.location.assign(response.data.authorization_url) }
    catch (err: any) { setError(err.response?.data?.detail || `Could not enable reviewed sending for ${providerInfo[provider].label}.`); setBusy("") }
  }

  async function sync(provider: Provider) {
    setBusy(`sync:${provider}`); setError(""); setNotice("")
    try { const response = await api.post<{ candidates: Candidate[]; scanned_count: number }>(`/integrations/email/${provider}/sync`); setCandidates(current => ({ ...current, [provider]: response.data.candidates })); setCounts(current => ({ ...current, [provider]: response.data.scanned_count })); setNotice(`Checked ${response.data.scanned_count} recent messages. Review possible job alerts below.`); await load() }
    catch (err: any) { setError(err.response?.data?.detail || "Could not check this mailbox.") }
    finally { setBusy("") }
  }

  async function importCandidate(provider: Provider, candidate: Candidate) {
    setBusy(`import:${candidate.message_id}`); setError("")
    try { await api.post(`/integrations/email/${provider}/import`, { candidate }); setCandidates(current => ({ ...current, [provider]: current[provider].filter(item => item.message_id !== candidate.message_id) })); setNotice(`Added “${candidate.title}” to your Opportunity Inbox.`) }
    catch (err: any) { setError(err.response?.data?.detail || "Could not import this listing.") }
    finally { setBusy("") }
  }

  async function dismissCandidate(candidate: Candidate) {
    setBusy(`dismiss:${candidate.id}`); setError("")
    try { await api.delete(`/integrations/email/candidates/${candidate.id}`); setCandidates(current => ({ ...current, [candidate.provider]: current[candidate.provider].filter(item => item.id !== candidate.id) })); setNotice("Job alert dismissed.") }
    catch (err: any) { setError(err.response?.data?.detail || "Could not dismiss this alert.") }
    finally { setBusy("") }
  }

  async function disconnect(provider: Provider) {
    setBusy(`disconnect:${provider}`); setError("")
    try { await api.delete(`/integrations/email/${provider}`); setConnections(current => current.filter(item => item.provider !== provider)); setCandidates(current => ({ ...current, [provider]: [] })); setNotice(`${providerInfo[provider].label} disconnected. Stored mailbox tokens were removed.`) }
    catch (err: any) { setError(err.response?.data?.detail || "Could not disconnect this mailbox.") }
    finally { setBusy("") }
  }

  return <main className="mx-auto max-w-5xl space-y-6">
    <header><p className="mb-1 text-sm font-medium text-primary">AUTHORIZED SOURCES</p><h1 className="text-3xl font-semibold tracking-tight">Email Integrations</h1><p className="mt-2 max-w-3xl text-muted-foreground">Connect Gmail or Outlook to find job alerts. Sending permission is requested only to deliver an employer email that you reviewed and explicitly confirm.</p></header>
    {error && <div role="alert" className="flex items-center gap-2 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive"><AlertCircle className="h-4 w-4"/>{error}</div>}{notice && <div role="status" className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 p-3 text-sm">{notice}</div>}
    {status && !status.enabled && <div className="rounded-lg border bg-muted/50 p-4 text-sm text-muted-foreground">Email integrations are currently disabled by the server administrator. Set <code>ENABLE_EMAIL_INTEGRATION=true</code> and configure OAuth credentials to enable them.</div>}
    <div className="grid gap-4 md:grid-cols-2">{(["gmail", "outlook"] as Provider[]).map(provider => {
      const connected = connections.find(item => item.provider === provider)
      const configured = status?.providers[provider] || false
      return <Card key={provider}><CardHeader><CardTitle className="flex items-center justify-between"><span className="flex items-center gap-2"><Mail className="h-5 w-5"/>{providerInfo[provider].label}</span>{connected ? <Badge><CheckCircle2 className="mr-1 h-3 w-3"/>Connected</Badge> : <Badge variant="outline">Not connected</Badge>}</CardTitle><CardDescription>{providerInfo[provider].detail} · read-only inbox access</CardDescription></CardHeader><CardContent className="space-y-4">{connected ? <><div className="text-sm"><p className="font-medium">{connected.email_address}</p><p className="mt-1 text-xs text-muted-foreground">{connected.last_sync_at ? `Last checked ${new Date(connected.last_sync_at).toLocaleString()}` : `Connected ${new Date(connected.connected_at).toLocaleDateString()}`}</p><p className={`mt-1 text-xs ${connected.can_send ? "text-emerald-700" : "text-amber-700"}`}>{connected.can_send ? "Reviewed outreach sending enabled" : "Sending permission not granted"}</p></div><div className="flex flex-wrap gap-2"><Button onClick={() => sync(provider)} disabled={!!busy}><RefreshCw className={`mr-2 h-4 w-4 ${busy === `sync:${provider}` ? "animate-spin" : ""}`}/>Find job alerts</Button>{!connected.can_send && <Button variant="outline" onClick={() => enableSending(provider)} disabled={!status?.enabled || !configured || !!busy}>Enable reviewed sending</Button>}<Button variant="outline" onClick={() => disconnect(provider)} disabled={!!busy}><Unplug className="mr-2 h-4 w-4"/>Disconnect</Button></div></> : <><p className="text-sm text-muted-foreground">Connect to scan recent messages. Sending permission is a separate opt-in.</p><Button onClick={() => connect(provider)} disabled={!status?.enabled || !configured || !!busy}>{busy === provider ? "Opening authorization…" : `Connect ${providerInfo[provider].label}`}</Button>{status?.enabled && !configured && <p className="text-xs text-muted-foreground">OAuth client credentials are not configured.</p>}</>}</CardContent></Card>
    })}</div>
    {(["gmail", "outlook"] as Provider[]).map(provider => candidates[provider].length > 0 && <section key={`candidate-${provider}`} className="space-y-3"><div><h2 className="text-xl font-semibold">Review {providerInfo[provider].label} job alerts</h2><p className="text-sm text-muted-foreground">{candidates[provider].length} saved review items. Nothing is imported until you choose.</p></div><div className="grid gap-3">{candidates[provider].map(candidate => <Card key={candidate.id}><CardContent className="flex flex-col justify-between gap-4 p-4 sm:flex-row sm:items-center"><div className="min-w-0"><p className="font-medium">{candidate.title}</p><p className="text-sm text-muted-foreground">{candidate.company} · {candidate.location}</p><p className="mt-1 truncate text-xs text-muted-foreground">{candidate.subject}</p><a className="mt-1 inline-block text-xs text-primary underline" href={candidate.application_url} target="_blank" rel="noopener noreferrer">Review application link</a>{candidate.duplicate && <p className="mt-1 text-xs font-medium text-amber-700">Possible duplicate: a matching inbox listing already exists.</p>}</div><div className="flex gap-2"><Button variant="outline" onClick={() => dismissCandidate(candidate)} disabled={!!busy}>Dismiss</Button><Button onClick={() => importCandidate(provider, candidate)} disabled={!!busy || candidate.duplicate}>{busy === `import:${candidate.message_id}` ? "Importing…" : candidate.duplicate ? "Already in inbox" : "Import listing"}</Button></div></CardContent></Card>)}</div></section>)}
    <Card><CardHeader><CardTitle>Your control and privacy</CardTitle></CardHeader><CardContent className="space-y-2 text-sm text-muted-foreground"><p>Job-alert matches are shown for review before import. Sending capability is used only when you explicitly confirm a saved employer outreach draft; ApplyPilot does not send automatically. The daily send limit is 10 messages per account.</p><p>Disconnect removes the stored access and refresh tokens. You can also revoke the app from your Google or Microsoft account settings.</p></CardContent></Card>
  </main>
}
