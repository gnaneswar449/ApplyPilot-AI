"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { api } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { AlertCircle, Download, FileText, Loader2, Sparkles } from "lucide-react"

type Analysis = {
  score: number
  checks: { id: string; label: string; passed: boolean; severity: string; detail?: string }[]
  word_count: number
  matched_keywords: string[]
  missing_keywords: string[]
  requested_keywords: string[]
  summary: string
}
type Version = {
  id: string
  title: string
  content: { ats_analysis?: Analysis; job_description?: string; target_role?: string; company?: string }
  rendered_text: string | null
  match_score: number | null
  created_at: string
}
type ParsedResume = {
  raw_text: string
  skills: string[]
  education: { text: string }[]
  experience: { text: string }[]
  projects: { text: string }[]
  certifications: string[]
}

export default function ResumeReviewPage() {
  const [parsedResume, setParsedResume] = useState<ParsedResume | null>(null)
  const [role, setRole] = useState("")
  const [company, setCompany] = useState("")
  const [jobDescription, setJobDescription] = useState("")
  const [versions, setVersions] = useState<Version[]>([])
  const [selected, setSelected] = useState<Version | null>(null)
  const [draft, setDraft] = useState("")
  const [title, setTitle] = useState("")
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")

  function chooseVersion(version: Version) {
    setSelected(version)
    setDraft(version.rendered_text || "")
    setTitle(version.title)
    setAnalysis(version.content.ats_analysis || null)
  }

  useEffect(() => {
    let active = true
    Promise.all([api.get<ParsedResume>("/resumes/me/parsed"), api.get<Version[]>("/resumes/versions")]).then(([parsed, history]) => {
      if (!active) return
      setError(""); setParsedResume(parsed.data); setVersions(history.data)
      if (history.data.length) chooseVersion(history.data[0])
    }).catch(err => {
      if (active) setError(err.response?.data?.detail || "Upload and parse a master resume before opening the studio.")
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function analyze() {
    setBusy(true); setError(""); setNotice("")
    try {
      const response = await api.post<Analysis>("/resumes/analyze", { job_description: jobDescription })
      setAnalysis(response.data)
      setNotice("ATS guidance refreshed from your master resume.")
    } catch (err: any) { setError(err.response?.data?.detail || "Could not analyze this resume.") }
    finally { setBusy(false) }
  }

  async function createTailored() {
    setBusy(true); setError(""); setNotice("")
    try {
      const response = await api.post<Version>("/resumes/tailor", { target_role: role, company, job_description: jobDescription })
      setVersions(current => [response.data, ...current])
      chooseVersion(response.data)
      setNotice("A source-preserving tailored version was created.")
    } catch (err: any) { setError(err.response?.data?.detail || "Could not create a tailored version.") }
    finally { setBusy(false) }
  }

  async function saveVersion() {
    if (!selected) return
    setBusy(true); setError(""); setNotice("")
    try {
      const response = await api.put<Version>(`/resumes/versions/${selected.id}`, { title, rendered_text: draft })
      setVersions(current => current.map(item => item.id === response.data.id ? response.data : item))
      chooseVersion(response.data)
      setNotice("Version saved and ATS checks recalculated.")
    } catch (err: any) { setError(err.response?.data?.detail || "Could not save this version.") }
    finally { setBusy(false) }
  }

  async function exportVersion() {
    if (!selected) return
    try {
      const response = await api.get(`/resumes/versions/${selected.id}/export`, { responseType: "blob" })
      const url = URL.createObjectURL(response.data)
      const anchor = document.createElement("a")
      anchor.href = url; anchor.download = "applypilot-resume.txt"; anchor.click()
      URL.revokeObjectURL(url)
    } catch { setError("Could not export this version.") }
  }

  if (loading) return <div className="mx-auto max-w-6xl p-8 text-sm text-muted-foreground">Loading Resume Studio…</div>

  return (
    <main className="mx-auto max-w-6xl space-y-6 pb-12">
      <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div><Link href="/resume-studio" className="text-sm text-muted-foreground hover:underline">← Resume Studio</Link><h1 className="mt-2 text-3xl font-semibold">Resume Review & Tailoring</h1><p className="mt-1 text-muted-foreground">Create an editable role version grounded in your uploaded resume.</p></div>
        <Badge variant="secondary">Source resume stays intact</Badge>
      </header>
      {error && <div role="alert" className="flex items-center gap-2 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive"><AlertCircle className="h-4 w-4" />{error}</div>}
      {notice && <div role="status" className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 p-3 text-sm">{notice}</div>}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-6">
          <Card>
            <CardHeader><CardTitle className="flex items-center gap-2"><Sparkles className="h-5 w-5"/>Tailor for a role</CardTitle><CardDescription>We identify matching skills already present in your resume and retain the complete source text. No experience is invented.</CardDescription></CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2"><div className="space-y-2"><Label htmlFor="target-role">Target role</Label><Input id="target-role" value={role} onChange={e => setRole(e.target.value)} placeholder="e.g. Frontend Engineer" maxLength={120}/></div><div className="space-y-2"><Label htmlFor="company">Company (optional)</Label><Input id="company" value={company} onChange={e => setCompany(e.target.value)} placeholder="e.g. Acme" maxLength={120}/></div></div>
              <div className="space-y-2"><Label htmlFor="job-description">Job description</Label><textarea id="job-description" value={jobDescription} onChange={e => setJobDescription(e.target.value)} placeholder="Paste the job description to analyze relevant skills and ATS checks…" maxLength={12000} className="min-h-36 w-full rounded-md border bg-background px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-ring" /></div>
              <div className="flex flex-wrap gap-2"><Button onClick={analyze} variant="outline" disabled={busy}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Analyze master resume</Button><Button onClick={createTailored} disabled={busy || role.trim().length < 2 || jobDescription.trim().length < 40}>{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}Create tailored version</Button></div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle className="flex items-center gap-2"><FileText className="h-5 w-5"/>Editable preview</CardTitle><CardDescription>Review and edit the selected version. Saved edits recalculate the ATS guidance.</CardDescription></CardHeader>
            <CardContent className="space-y-3">
              {selected ? <><div className="space-y-2"><Label htmlFor="version-title">Version title</Label><Input id="version-title" value={title} onChange={e => setTitle(e.target.value)} maxLength={255}/></div><textarea aria-label="Resume preview and editor" value={draft} onChange={e => setDraft(e.target.value)} className="min-h-[480px] w-full rounded-md border bg-background px-4 py-3 font-mono text-sm leading-6 outline-none focus:ring-2 focus:ring-ring"/><div className="flex flex-wrap gap-2"><Button onClick={saveVersion} disabled={busy || !draft.trim()}>Save changes</Button><Button variant="outline" onClick={exportVersion}><Download className="mr-2 h-4 w-4"/>Export TXT</Button></div></> : <div className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">Create a tailored version to start editing. The master resume remains unchanged.</div>}
            </CardContent>
          </Card>
        </div>

        <aside className="space-y-6">
          <Card>
            <CardHeader><CardTitle>Resume highlights</CardTitle><CardDescription>Extracted from your source resume. Check each item before using it.</CardDescription></CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">Recognized skills</p>
                <div className="flex flex-wrap gap-1">{parsedResume?.skills.length ? parsedResume.skills.map(skill => <Badge key={skill} variant="secondary">{skill}</Badge>) : <span className="text-sm text-muted-foreground">No listed skills recognized.</span>}</div>
              </div>
              {[
                { title: "Experience", entries: parsedResume?.experience ?? [] },
                { title: "Education", entries: parsedResume?.education ?? [] },
                { title: "Projects", entries: parsedResume?.projects ?? [] },
              ].map(section => <details key={section.title} className="rounded-md border px-3 py-2">
                <summary className="cursor-pointer text-sm font-medium">{section.title} <span className="text-muted-foreground">({section.entries.length})</span></summary>
                <div className="mt-3 space-y-2">{section.entries.length ? section.entries.map((entry, index) => <p key={`${section.title}-${index}`} className="whitespace-pre-wrap text-xs leading-5 text-muted-foreground">{entry.text}</p>) : <p className="text-xs text-muted-foreground">No section recognized.</p>}</div>
              </details>)}
              <details className="rounded-md border px-3 py-2">
                <summary className="cursor-pointer text-sm font-medium">Certifications <span className="text-muted-foreground">({parsedResume?.certifications.length ?? 0})</span></summary>
                <ul className="mt-3 list-inside list-disc space-y-1 text-xs text-muted-foreground">{parsedResume?.certifications.length ? parsedResume.certifications.map((item, index) => <li key={`${item}-${index}`}>{item}</li>) : <li>No section recognized.</li>}</ul>
              </details>
              <details className="rounded-md border px-3 py-2">
                <summary className="cursor-pointer text-sm font-medium">Extracted text</summary>
                <pre className="mt-3 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs leading-5 text-muted-foreground">{parsedResume?.raw_text}</pre>
              </details>
            </CardContent>
          </Card>
          <Card><CardHeader><CardTitle>Version history</CardTitle><CardDescription>{versions.length} saved {versions.length === 1 ? "version" : "versions"}</CardDescription></CardHeader><CardContent className="space-y-2">{versions.length ? versions.map(version => <button key={version.id} onClick={() => chooseVersion(version)} className={`w-full rounded-lg border p-3 text-left transition hover:bg-muted ${selected?.id === version.id ? "border-primary bg-muted" : ""}`}><span className="block truncate text-sm font-medium">{version.title}</span><span className="mt-1 block text-xs text-muted-foreground">{new Date(version.created_at).toLocaleString()}</span></button>) : <p className="text-sm text-muted-foreground">Your tailored versions will appear here.</p>}</CardContent></Card>
          <Card><CardHeader><CardTitle>ATS guidance</CardTitle><CardDescription>{analysis ? `Review score · ${analysis.score}/100` : "Run an analysis to see suggestions."}</CardDescription></CardHeader><CardContent className="space-y-4">{analysis && <><div className="space-y-2">{analysis.checks.map(check => <div key={check.id} className="flex items-start justify-between gap-3 text-sm"><span>{check.label}{check.detail ? <span className="ml-1 text-xs text-muted-foreground">({check.detail})</span> : null}</span><Badge variant={check.passed ? "default" : "secondary"}>{check.passed ? "Pass" : "Review"}</Badge></div>)}</div><div><p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">Matched skills</p><div className="flex flex-wrap gap-1">{analysis.matched_keywords.length ? analysis.matched_keywords.map(skill => <Badge key={skill} variant="secondary">{skill}</Badge>) : <span className="text-xs text-muted-foreground">No listed matches</span>}</div></div><div><p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">JD skills to review</p><div className="flex flex-wrap gap-1">{analysis.missing_keywords.length ? analysis.missing_keywords.map(skill => <Badge key={skill} variant="outline">{skill}</Badge>) : <span className="text-xs text-muted-foreground">None detected</span>}</div></div><p className="text-xs text-muted-foreground">{analysis.summary}</p></>}</CardContent></Card>
          <p className="px-1 text-xs text-muted-foreground">ATS scoring is a transparent checklist, not a hiring prediction. Verify every claim before applying.</p>
        </aside>
      </div>
    </main>
  )
}
