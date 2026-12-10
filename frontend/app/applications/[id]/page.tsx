"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { AlertCircle, CheckCircle2, Clipboard, ExternalLink, Loader2, Mail, Send, ShieldCheck } from "lucide-react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type ResumeVersion = { id: string; title: string; match_score: number | null; content: { ats_analysis?: { score?: number } } }
type Application = { id: string; title: string; company: string; status: string; cover_letter: string; form_answers: Record<string, unknown>; notes: string | null; resume_version_id: string | null; application_url: string | null; location: string | null; work_mode: string | null; approved_at: string | null; submitted_at: string | null }
type OutreachDraft = { id: string; recipient_email: string; subject: string; body: string; status: string; provider: "gmail" | "outlook" | null; sent_at: string | null }
type MailConnection = { provider: "gmail" | "outlook"; email_address: string; can_send: boolean }

export default function ApplicationPacketPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const [application, setApplication] = useState<Application | null>(null)
  const [versions, setVersions] = useState<ResumeVersion[]>([])
  const [outreachDrafts, setOutreachDrafts] = useState<OutreachDraft[]>([])
  const [mailConnections, setMailConnections] = useState<MailConnection[]>([])
  const [recipient, setRecipient] = useState("")
  const [outreachProvider, setOutreachProvider] = useState<"gmail" | "outlook">("gmail")
  const [coverLetter, setCoverLetter] = useState("")
  const [answers, setAnswers] = useState("{}")
  const [notes, setNotes] = useState("")
  const [resumeVersionId, setResumeVersionId] = useState("")
  const [reviewed, setReviewed] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [outreachBusy, setOutreachBusy] = useState("")
  const [packetCopyBusy, setPacketCopyBusy] = useState(false)
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")

  async function load() {
    try {
      const response = await api.get<Application>(`/applications/${id}`)
      setError("")
      setApplication(response.data); setCoverLetter(response.data.cover_letter); setAnswers(JSON.stringify(response.data.form_answers || {}, null, 2)); setNotes(response.data.notes || ""); setResumeVersionId(response.data.resume_version_id || "")
      try { const history = await api.get<ResumeVersion[]>("/resumes/versions"); setVersions(history.data) } catch { setVersions([]) }
      try { const drafts = await api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`); setOutreachDrafts(drafts.data) } catch { setOutreachDrafts([]) }
      try { const connections = await api.get<MailConnection[]>("/integrations/email/connections"); setMailConnections(connections.data); const sender = connections.data.find(connection => connection.can_send); if (sender) setOutreachProvider(sender.provider) } catch { setMailConnections([]) }
    } catch (err: any) { setError(err.response?.data?.detail || "Could not load this application packet.") }
    finally { setLoading(false) }
  }
  useEffect(() => {
    let active = true
    if (!id) return () => { active = false }
    api.get<Application>(`/applications/${id}`).then(async response => {
      if (!active) return
      setError("")
      setApplication(response.data); setCoverLetter(response.data.cover_letter); setAnswers(JSON.stringify(response.data.form_answers || {}, null, 2)); setNotes(response.data.notes || ""); setResumeVersionId(response.data.resume_version_id || "")
      const [history, drafts, connections] = await Promise.allSettled([
        api.get<ResumeVersion[]>("/resumes/versions"),
        api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`),
        api.get<MailConnection[]>("/integrations/email/connections"),
      ])
      if (!active) return
      setVersions(history.status === "fulfilled" ? history.value.data : [])
      setOutreachDrafts(drafts.status === "fulfilled" ? drafts.value.data : [])
      const linked = connections.status === "fulfilled" ? connections.value.data : []
      setMailConnections(linked)
      const sender = linked.find(connection => connection.can_send)
      if (sender) setOutreachProvider(sender.provider)
    }).catch(err => { if (active) setError(err.response?.data?.detail || "Could not load this application packet.") })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id])

  async function save() {
    if (!application) return
    setBusy(true); setError(""); setNotice("")
    try {
      const formAnswers = JSON.parse(answers)
      if (!formAnswers || Array.isArray(formAnswers) || typeof formAnswers !== "object") throw new Error("Form answers must be a JSON object.")
      await api.put(`/applications/${id}`, { cover_letter: coverLetter, form_answers: formAnswers, notes, resume_version_id: resumeVersionId || null })
      setNotice("Application packet saved."); await load()
    } catch (err: any) { setError(err.message === "Form answers must be a JSON object." ? err.message : err.response?.data?.detail || "Check the form answers JSON and try again.") }
    finally { setBusy(false) }
  }

  async function approve() {
    if (!reviewed) return
    setBusy(true); setError(""); setNotice("")
    try { await api.post(`/applications/${id}/approve`, { acknowledge_review: true }); setReviewed(false); setNotice("Application packet approved. You can now open the employer’s application page."); await load() }
    catch (err: any) { setError(err.response?.data?.detail || "Could not approve this packet.") }
    finally { setBusy(false) }
  }

  async function markSubmitted() {
    if (!window.confirm("Confirm that you submitted this application on the employer's site?")) return
    setBusy(true); setError("")
    try { await api.patch(`/applications/${id}/status`, { status: "submitted" }); setNotice("Marked as submitted. Update the tracker when the employer responds."); await load() }
    catch (err: any) { setError(err.response?.data?.detail || "Could not update application status.") }
    finally { setBusy(false) }
  }

  async function copyBrowserPacket() {
    setPacketCopyBusy(true); setError(""); setNotice("")
    try {
      const [userResponse, profileResponse] = await Promise.all([
        api.get("/users/me"), api.get("/users/profile").catch(() => ({ data: {} })),
      ])
      const formAnswers = JSON.parse(answers)
      const profile = profileResponse.data || {}
      const fullName = profile.full_name || userResponse.data.full_name || ""
      const packet = {
        email: userResponse.data.email,
        full_name: fullName,
        role: application?.title,
        company: application?.company,
        profile: { full_name: fullName, email: userResponse.data.email, phone: profile.phone || "", location: profile.location || "", summary: profile.summary || "", skills: profile.skills || [] },
        cover_letter: coverLetter,
        form_answers: formAnswers,
      }
      await navigator.clipboard.writeText(JSON.stringify(packet, null, 2))
      setNotice("Reviewed application packet copied. Paste it into the ApplyPilot Form Assistant extension.")
    } catch (err: any) { setError(err.message || "Could not copy the browser assistant packet.") }
    finally { setPacketCopyBusy(false) }
  }

  async function createOutreachDraft() {
    setOutreachBusy("create"); setError(""); setNotice("")
    try {
      await api.post(`/applications/${id}/outreach-drafts`, { recipient_email: recipient })
      setNotice("Employer email draft created. Review and edit it before sending.")
      const drafts = await api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`)
      setOutreachDrafts(drafts.data)
    } catch (err: any) { setError(err.response?.data?.detail || "Could not create the outreach draft.") }
    finally { setOutreachBusy("") }
  }

  async function saveOutreachDraft(draft: OutreachDraft) {
    setOutreachBusy(`save:${draft.id}`); setError(""); setNotice("")
    try {
      await api.put(`/applications/${id}/outreach-drafts/${draft.id}`, { recipient_email: draft.recipient_email, subject: draft.subject, body: draft.body })
      setNotice("Outreach draft saved.")
      const drafts = await api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`)
      setOutreachDrafts(drafts.data)
    } catch (err: any) { setError(err.response?.data?.detail || "Could not save the outreach draft.") }
    finally { setOutreachBusy("") }
  }

  async function sendOutreachDraft(draft: OutreachDraft) {
    if (!window.confirm(`Send this email to ${draft.recipient_email} from ${outreachProvider}? This sends the exact subject and message shown above.`)) return
    setOutreachBusy(`send:${draft.id}`); setError(""); setNotice("")
    try {
      await api.put(`/applications/${id}/outreach-drafts/${draft.id}`, { recipient_email: draft.recipient_email, subject: draft.subject, body: draft.body })
      await api.post(`/applications/${id}/outreach-drafts/${draft.id}/send`, { provider: outreachProvider, confirm_send: true })
      setNotice("Email sent. The delivery was recorded in your application packet.")
      const drafts = await api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`)
      setOutreachDrafts(drafts.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not send the reviewed outreach email.")
      try { const drafts = await api.get<OutreachDraft[]>(`/applications/${id}/outreach-drafts`); setOutreachDrafts(drafts.data) } catch { /* keep the send error visible */ }
    }
    finally { setOutreachBusy("") }
  }

  function updateLocalDraft(draft: OutreachDraft, field: "recipient_email" | "subject" | "body", value: string) {
    setOutreachDrafts((items) => items.map((item) => item.id === draft.id ? { ...item, [field]: value } : item))
  }

  if (loading) return <div className="flex items-center gap-2 p-8 text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin"/>Loading application packet…</div>
  if (!application) return <main className="mx-auto max-w-3xl space-y-4"><Link href="/applications" className="text-sm text-primary underline">← Applications</Link><div role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-4 text-sm text-destructive">{error || "Application not found."}</div></main>
  const editable = application.status === "draft"

  return <main className="mx-auto max-w-5xl space-y-6">
    <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end"><div><Link href="/applications" className="text-sm text-muted-foreground hover:underline">← Applications</Link><p className="mt-3 text-sm font-medium text-primary">APPLICATION PACKET</p><h1 className="mt-1 text-3xl font-semibold tracking-tight">{application.title}</h1><p className="mt-1 text-muted-foreground">{application.company}{application.location ? ` · ${application.location}` : ""}{application.work_mode ? ` · ${application.work_mode}` : ""}</p></div><Badge variant={application.status === "rejected" ? "destructive" : application.status === "submitted" || application.status === "interview" ? "default" : "secondary"}>{application.status}</Badge></header>
    {error && <div role="alert" className="flex items-center gap-2 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive"><AlertCircle className="h-4 w-4"/>{error}</div>}{notice && <div role="status" className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 p-3 text-sm">{notice}</div>}
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
      <Card><CardHeader><CardTitle>Review your application materials</CardTitle><CardDescription>Drafted from your profile and resume. Edit every detail before approval.</CardDescription></CardHeader><CardContent className="space-y-4">
        <div className="space-y-2"><Label htmlFor="cover-letter">Cover letter</Label><textarea id="cover-letter" value={coverLetter} onChange={event => setCoverLetter(event.target.value)} readOnly={!editable} className="min-h-[300px] w-full rounded-md border bg-background px-3 py-2 text-sm leading-6 outline-none focus:ring-2 focus:ring-ring read-only:bg-muted"/></div>
        <div className="space-y-2"><Label htmlFor="form-answers">Application form answers (JSON)</Label><textarea id="form-answers" value={answers} onChange={event => setAnswers(event.target.value)} readOnly={!editable} className="min-h-32 w-full rounded-md border bg-background px-3 py-2 font-mono text-sm outline-none focus:ring-2 focus:ring-ring read-only:bg-muted"/><p className="text-xs text-muted-foreground">Add only answers you have verified. Example: {`{"work_authorization":"Yes"}`}</p></div>
        <div className="space-y-2"><Label htmlFor="notes">Private notes</Label><Input id="notes" value={notes} onChange={event => setNotes(event.target.value)} readOnly={!editable} maxLength={5000}/></div>
        <div className="space-y-2"><Label htmlFor="resume-version">Resume version</Label><select id="resume-version" value={resumeVersionId} onChange={event => setResumeVersionId(event.target.value)} disabled={!editable} className="h-10 w-full rounded-md border bg-background px-3 text-sm disabled:bg-muted"><option value="">No tailored version selected</option>{versions.map(version => { const score = version.content?.ats_analysis?.score; return <option key={version.id} value={version.id}>{version.title}{score != null ? ` · ATS ${score}/100` : ""}</option> })}</select><p className="text-xs text-muted-foreground">A role-specific, source-preserving variant is prepared automatically. Review the ATS checklist and export it from <Link href="/resume-studio/review" className="text-primary underline">Resume Studio</Link> before uploading.</p></div>
        {editable && <Button onClick={save} disabled={busy || coverLetter.trim().length < 20}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Save packet</Button>}
      </CardContent></Card>
      <aside className="space-y-6"><Card><CardHeader><CardTitle className="flex items-center gap-2"><ShieldCheck className="h-5 w-5"/>Approval</CardTitle><CardDescription>Review the packet, then use the browser assistant to fill supported fields. You control the final submission.</CardDescription></CardHeader><CardContent className="space-y-4">{editable ? <><label className="flex items-start gap-3 text-sm"><input type="checkbox" checked={reviewed} onChange={event => setReviewed(event.target.checked)} className="mt-1 h-4 w-4 accent-primary"/><span>I reviewed the cover letter, answers, and selected resume. They are accurate and ready to use.</span></label><Button className="w-full" onClick={approve} disabled={!reviewed || busy}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Approve packet</Button></> : application.status === "approved" ? <><div className="flex items-center gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-emerald-600"/>Approved {application.approved_at ? new Date(application.approved_at).toLocaleDateString() : ""}</div>{application.application_url ? <><Button asChild className="w-full"><a href={application.application_url} target="_blank" rel="noopener noreferrer"><ExternalLink className="mr-2 h-4 w-4"/>Open employer application</a></Button><Button variant="outline" className="w-full" onClick={copyBrowserPacket} disabled={packetCopyBusy}>{packetCopyBusy ? <Loader2 className="mr-2 h-4 w-4 animate-spin"/> : <Clipboard className="mr-2 h-4 w-4"/>}Copy browser assistant packet</Button><p className="text-xs text-muted-foreground">Install the local extension from <code>browser-extension/</code>. It fills recognized blank fields but never submits.</p><Button variant="outline" className="w-full" onClick={markSubmitted} disabled={busy}>Mark submitted after you finish</Button></> : <p className="text-sm text-muted-foreground">No employer application URL was available.</p>}</> : <p className="text-sm text-muted-foreground">This packet is {application.status}. Use the tracker to record the next available status.</p>}</CardContent></Card>
        <Card><CardHeader><CardTitle>Application workflow</CardTitle></CardHeader><CardContent className="space-y-3 text-sm"><div className="flex justify-between"><span className="text-muted-foreground">Packet created</span><span>✓</span></div><div className="flex justify-between"><span className="text-muted-foreground">User approval</span><span>{application.approved_at ? "✓" : "Pending"}</span></div><div className="flex justify-between"><span className="text-muted-foreground">Submission recorded</span><span>{application.submitted_at ? new Date(application.submitted_at).toLocaleDateString() : "Pending"}</span></div></CardContent></Card></aside>
    </div>
    <Card><CardHeader><CardTitle className="flex items-center gap-2"><Mail className="h-5 w-5"/>Employer outreach</CardTitle><CardDescription>Create a personalized cold email from facts in your profile and resume. Review every field; sending requires your confirmation.</CardDescription></CardHeader><CardContent className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row"><div className="flex-1 space-y-2"><Label htmlFor="outreach-recipient">Contact email</Label><Input id="outreach-recipient" type="email" value={recipient} onChange={event => setRecipient(event.target.value)} placeholder="recruiter@company.com" /></div><div className="flex items-end"><Button variant="outline" onClick={createOutreachDraft} disabled={!!outreachBusy || !recipient.includes("@")}>Create email draft</Button></div></div>
      {mailConnections.length === 0 && <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">Connect Gmail or Outlook in <Link href="/integrations" className="text-primary underline">Integrations</Link> to send a reviewed draft.</p>}
      {outreachDrafts.map(draft => <article key={draft.id} className="space-y-3 rounded-xl border p-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><p className="font-medium">{draft.status === "sent" ? "Sent outreach" : draft.status === "sending" ? "Send outcome needs review" : "Review email draft"}</p><Badge variant={draft.status === "sent" ? "default" : "outline"}>{draft.status}</Badge></div>
        {draft.status === "sending" && <p role="alert" className="text-sm text-amber-700">The provider response was uncertain. Check the selected mailbox’s Sent Items before taking any further action.</p>}
        {draft.status === "sent" ? <div className="text-sm text-muted-foreground"><p>To: {draft.recipient_email}</p><p>Sent with {draft.provider} · {draft.sent_at ? new Date(draft.sent_at).toLocaleString() : ""}</p><p className="mt-2 font-medium text-foreground">{draft.subject}</p><pre className="mt-2 whitespace-pre-wrap font-sans">{draft.body}</pre></div> : draft.status === "draft" ? <>
          <div className="space-y-2"><Label htmlFor={`recipient-${draft.id}`}>Recipient</Label><Input id={`recipient-${draft.id}`} type="email" value={draft.recipient_email} onChange={event => updateLocalDraft(draft, "recipient_email", event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor={`subject-${draft.id}`}>Subject</Label><Input id={`subject-${draft.id}`} value={draft.subject} maxLength={255} onChange={event => updateLocalDraft(draft, "subject", event.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor={`body-${draft.id}`}>Message</Label><textarea id={`body-${draft.id}`} value={draft.body} maxLength={10000} onChange={event => updateLocalDraft(draft, "body", event.target.value)} className="min-h-52 w-full rounded-md border bg-background px-3 py-2 text-sm leading-6" /></div>
          <div className="flex flex-wrap items-center gap-2"><Button variant="outline" onClick={() => saveOutreachDraft(draft)} disabled={!!outreachBusy}>{outreachBusy === `save:${draft.id}` ? <Loader2 className="mr-2 h-4 w-4 animate-spin"/> : null}Save edits</Button><select aria-label="Sender mailbox" value={outreachProvider} onChange={event => setOutreachProvider(event.target.value as "gmail" | "outlook")} className="h-10 rounded-md border bg-background px-3 text-sm">{mailConnections.map(connection => <option key={connection.provider} value={connection.provider} disabled={!connection.can_send}>{connection.provider} · {connection.can_send ? connection.email_address : "reconnect to enable sending"}</option>)}</select><Button onClick={() => sendOutreachDraft(draft)} disabled={!!outreachBusy || !mailConnections.some(connection => connection.provider === outreachProvider && connection.can_send)}><Send className="mr-2 h-4 w-4"/>Review & send</Button></div>
          {!mailConnections.some(connection => connection.can_send) && <p className="text-xs text-muted-foreground">Reconnect your mailbox in Integrations and approve the send permission to enable delivery.</p>}
        </> : null}
      </article>)}
      <p className="text-xs text-muted-foreground">ApplyPilot does not send automatically. Email is sent only after you review and confirm, and the account is limited to 10 messages per day.</p>
    </CardContent></Card>
  </main>
}
