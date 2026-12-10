"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { AlertCircle, CheckCircle2, ExternalLink, Loader2, ShieldCheck } from "lucide-react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type ResumeVersion = { id: string; title: string }
type Application = { id: string; title: string; company: string; status: string; cover_letter: string; form_answers: Record<string, unknown>; notes: string | null; resume_version_id: string | null; application_url: string | null; location: string | null; work_mode: string | null; approved_at: string | null; submitted_at: string | null }

export default function ApplicationPacketPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const [application, setApplication] = useState<Application | null>(null)
  const [versions, setVersions] = useState<ResumeVersion[]>([])
  const [coverLetter, setCoverLetter] = useState("")
  const [answers, setAnswers] = useState("{}")
  const [notes, setNotes] = useState("")
  const [resumeVersionId, setResumeVersionId] = useState("")
  const [reviewed, setReviewed] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")

  async function load() {
    setLoading(true); setError("")
    try {
      const response = await api.get<Application>(`/applications/${id}`)
      setApplication(response.data); setCoverLetter(response.data.cover_letter); setAnswers(JSON.stringify(response.data.form_answers || {}, null, 2)); setNotes(response.data.notes || ""); setResumeVersionId(response.data.resume_version_id || "")
      try { const history = await api.get<ResumeVersion[]>("/resumes/versions"); setVersions(history.data) } catch { setVersions([]) }
    } catch (err: any) { setError(err.response?.data?.detail || "Could not load this application packet.") }
    finally { setLoading(false) }
  }
  useEffect(() => { if (id) void load() }, [id])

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
    if (application?.application_url) window.open(application.application_url, "_blank", "noopener,noreferrer")
    setBusy(true); setError("")
    try { await api.patch(`/applications/${id}/status`, { status: "submitted" }); setNotice("Marked as submitted. Update the tracker when the employer responds."); await load() }
    catch (err: any) { setError(err.response?.data?.detail || "Could not update application status.") }
    finally { setBusy(false) }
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
        <div className="space-y-2"><Label htmlFor="resume-version">Resume version</Label><select id="resume-version" value={resumeVersionId} onChange={event => setResumeVersionId(event.target.value)} disabled={!editable} className="h-10 w-full rounded-md border bg-background px-3 text-sm disabled:bg-muted"><option value="">No tailored version selected</option>{versions.map(version => <option key={version.id} value={version.id}>{version.title}</option>)}</select><p className="text-xs text-muted-foreground">The selected version is linked for your reference. Export it from Resume Studio before uploading on the employer site.</p></div>
        {editable && <Button onClick={save} disabled={busy || coverLetter.trim().length < 20}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Save packet</Button>}
      </CardContent></Card>
      <aside className="space-y-6"><Card><CardHeader><CardTitle className="flex items-center gap-2"><ShieldCheck className="h-5 w-5"/>Approval</CardTitle><CardDescription>Approval records your decision to proceed. The employer’s site still handles the actual application.</CardDescription></CardHeader><CardContent className="space-y-4">{editable ? <><label className="flex items-start gap-3 text-sm"><input type="checkbox" checked={reviewed} onChange={event => setReviewed(event.target.checked)} className="mt-1 h-4 w-4 accent-primary"/><span>I reviewed the cover letter, answers, and selected resume. They are accurate and ready to use.</span></label><Button className="w-full" onClick={approve} disabled={!reviewed || busy}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Approve packet</Button></> : application.status === "approved" ? <><div className="flex items-center gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-emerald-600"/>Approved {application.approved_at ? new Date(application.approved_at).toLocaleDateString() : ""}</div>{application.application_url ? <Button className="w-full" onClick={markSubmitted} disabled={busy}><ExternalLink className="mr-2 h-4 w-4"/>Open employer site & mark submitted</Button> : <p className="text-sm text-muted-foreground">No employer application URL was available.</p>}</> : <p className="text-sm text-muted-foreground">This packet is {application.status}. Use the tracker to record the next available status.</p>}</CardContent></Card>
        <Card><CardHeader><CardTitle>Application workflow</CardTitle></CardHeader><CardContent className="space-y-3 text-sm"><div className="flex justify-between"><span className="text-muted-foreground">Packet created</span><span>✓</span></div><div className="flex justify-between"><span className="text-muted-foreground">User approval</span><span>{application.approved_at ? "✓" : "Pending"}</span></div><div className="flex justify-between"><span className="text-muted-foreground">Submission recorded</span><span>{application.submitted_at ? new Date(application.submitted_at).toLocaleDateString() : "Pending"}</span></div></CardContent></Card></aside>
    </div>
  </main>
}
