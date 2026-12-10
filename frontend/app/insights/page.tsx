"use client"

import { FormEvent, useEffect, useState } from "react"
import Link from "next/link"
import { Activity, ArrowUpRight, BookOpen, BrainCircuit, Briefcase, CircleHelp, Loader2, Sparkles, Target } from "lucide-react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

type Opportunity = { id: string; title: string; company: string; match_score: number | null; original_application_url: string }
type RoleInsight = { title: string; company?: string | null; requested_skills: string[]; matched_skills: string[]; skill_gaps: string[]; coverage_percent: number | null }
type InsightResult = {
  candidate_skills: string[]
  roles: RoleInsight[]
  overall_coverage_percent: number | null
  learning_priorities: { skill: string; priority: string; appears_in_roles: number; next_step: string }[]
  interview_questions: { question: string; focus: string; type: string }[]
  recommended_roles: Opportunity[]
  evidence_note: string
}

export default function CareerInsightsPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([])
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [targetRole, setTargetRole] = useState("")
  const [jobDescription, setJobDescription] = useState("")
  const [result, setResult] = useState<InsightResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    api.get("/opportunities/?limit=25&sort=match").then(({ data }) => setOpportunities(data.items || [])).catch(() => setOpportunities([]))
  }, [])

  async function analyze(event: FormEvent) {
    event.preventDefault()
    setError("")
    if (!jobDescription.trim() && selectedIds.length === 0) {
      setError("Paste a job description or select one or more saved opportunities to begin.")
      return
    }
    setLoading(true)
    try {
      const response = await api.post("/insights/analyze", {
        target_role: targetRole.trim() || undefined,
        job_description: jobDescription.trim() || undefined,
        opportunity_ids: selectedIds,
      })
      setResult(response.data)
    } catch (requestError: any) {
      setError(requestError.response?.data?.detail || "Career analysis could not be completed. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  function toggleOpportunity(id: string) {
    setSelectedIds((current) => {
      if (current.includes(id)) return current.filter((item) => item !== id)
      if (current.length >= 10) {
        setError("Select up to 10 saved opportunities per analysis.")
        return current
      }
      setError("")
      return [...current, id]
    })
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8">
      <section className="relative overflow-hidden rounded-3xl border bg-gradient-to-br from-primary/[0.11] via-background to-background p-6 md:p-9">
        <div className="pointer-events-none absolute -right-12 -top-16 h-64 w-64 rounded-full bg-primary/10 blur-3xl" />
        <div className="relative grid gap-7 lg:grid-cols-[1.15fr_0.85fr] lg:items-end">
          <div>
            <Badge variant="outline" className="mb-4 gap-1.5 border-primary/30 bg-background/70"><Sparkles className="h-3.5 w-3.5 text-primary" /> Career Intelligence</Badge>
            <h1 className="max-w-2xl text-3xl font-semibold tracking-tight md:text-4xl">Turn your next role into a clear plan.</h1>
            <p className="mt-3 max-w-xl leading-relaxed text-muted-foreground">Compare job requirements with the skills in your profile and resume. Get focused practice priorities and interview questions grounded in that evidence.</p>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div className="rounded-2xl border bg-background/70 p-4"><Target className="mb-3 h-5 w-5 text-primary" /><p className="text-sm font-medium">Skill gaps</p><p className="mt-1 text-xs text-muted-foreground">Know what to focus on</p></div>
            <div className="rounded-2xl border bg-background/70 p-4"><BrainCircuit className="mb-3 h-5 w-5 text-primary" /><p className="text-sm font-medium">Interview prep</p><p className="mt-1 text-xs text-muted-foreground">Practice role-based prompts</p></div>
            <div className="rounded-2xl border bg-background/70 p-4"><BookOpen className="mb-3 h-5 w-5 text-primary" /><p className="text-sm font-medium">Learning plan</p><p className="mt-1 text-xs text-muted-foreground">Prioritize recurring skills</p></div>
          </div>
        </div>
      </section>

      <form onSubmit={analyze} className="grid gap-6 lg:grid-cols-[0.92fr_1.08fr]">
        <Card className="h-fit">
          <CardHeader><CardTitle className="flex items-center gap-2"><Briefcase className="h-4 w-4 text-primary" />Choose a target</CardTitle><CardDescription>Compare against saved roles or paste a description.</CardDescription></CardHeader>
          <CardContent className="space-y-5">
            <div className="space-y-2"><label htmlFor="target-role" className="text-sm font-medium">Target role <span className="font-normal text-muted-foreground">(optional)</span></label><input id="target-role" value={targetRole} onChange={(event) => setTargetRole(event.target.value)} placeholder="e.g. Backend Engineer" maxLength={255} className="w-full rounded-md border bg-background px-3 py-2 text-sm outline-none ring-offset-background focus-visible:ring-2 focus-visible:ring-ring" /></div>
            <div className="space-y-2"><label htmlFor="job-description" className="text-sm font-medium">Job description</label><textarea id="job-description" value={jobDescription} onChange={(event) => setJobDescription(event.target.value)} placeholder="Paste the requirements and responsibilities here…" maxLength={20000} rows={8} className="w-full resize-y rounded-md border bg-background px-3 py-2 text-sm outline-none ring-offset-background focus-visible:ring-2 focus-visible:ring-ring" /><p className="text-right text-xs text-muted-foreground">{jobDescription.length.toLocaleString()} / 20,000</p></div>
            <div className="space-y-2"><div className="flex items-center justify-between"><p className="text-sm font-medium">Or choose saved opportunities</p><span className="text-xs text-muted-foreground">{selectedIds.length} selected</span></div>
              {opportunities.length === 0 ? <p className="rounded-lg border border-dashed p-4 text-xs text-muted-foreground">Save opportunities in your inbox to compare them here.</p> : <div className="max-h-52 space-y-1 overflow-y-auto rounded-lg border p-2">{opportunities.map((opportunity) => <label key={opportunity.id} className="flex cursor-pointer items-start gap-3 rounded-md p-2.5 hover:bg-accent/60"><input type="checkbox" checked={selectedIds.includes(opportunity.id)} disabled={!selectedIds.includes(opportunity.id) && selectedIds.length >= 10} onChange={() => toggleOpportunity(opportunity.id)} className="mt-0.5 h-4 w-4 accent-primary" /><span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">{opportunity.title}</span><span className="block truncate text-xs text-muted-foreground">{opportunity.company}</span></span>{opportunity.match_score != null && <Badge variant="secondary" className="text-[10px]">{opportunity.match_score}%</Badge>}</label>)}</div>}
            </div>
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading}>{loading ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Analyzing role evidence…</> : <><Activity className="mr-2 h-4 w-4" />Build my career plan</>}</Button>
            <p className="text-xs leading-relaxed text-muted-foreground">Analysis uses your saved skills and parsed resume text. Missing evidence does not prove you lack a skill.</p>
          </CardContent>
        </Card>

        <div className="space-y-6">
          {!result ? <Card className="flex min-h-[430px] items-center justify-center border-dashed"><CardContent className="max-w-sm pt-6 text-center"><div className="mx-auto mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-primary/10"><Target className="h-7 w-7 text-primary" /></div><h2 className="font-medium">Your role analysis will appear here</h2><p className="mt-2 text-sm text-muted-foreground">Choose a saved opportunity or add a job description to see your skill coverage, practice priorities, and interview prep.</p></CardContent></Card> : <>
            <Card>
              <CardHeader><div className="flex items-start justify-between gap-4"><div><CardTitle className="flex items-center gap-2"><Target className="h-4 w-4 text-primary" />Skill coverage</CardTitle><CardDescription className="mt-1">Compared with what your current profile and resume show.</CardDescription></div><div className="rounded-xl bg-primary/10 px-3 py-2 text-center"><p className="text-2xl font-semibold text-primary">{result.overall_coverage_percent == null ? "—" : `${result.overall_coverage_percent}%`}</p><p className="text-[10px] uppercase tracking-wide text-muted-foreground">coverage</p></div></div></CardHeader>
              <CardContent className="space-y-4">{result.roles.map((role, index) => <section key={`${role.title}-${index}`} className="rounded-xl border p-4"><div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-medium">{role.title}</h3>{role.company && <p className="text-xs text-muted-foreground">{role.company}</p>}</div>{role.coverage_percent != null && <Badge variant="outline">{role.coverage_percent}% match evidence</Badge>}</div><div className="mt-4 space-y-3"><div><p className="mb-1.5 text-xs font-medium text-muted-foreground">EVIDENCE FOUND</p><div className="flex flex-wrap gap-1.5">{role.matched_skills.length ? role.matched_skills.map((skill) => <Badge key={skill} className="bg-emerald-600/10 text-emerald-700 hover:bg-emerald-600/10 dark:text-emerald-300">{skill}</Badge>) : <span className="text-xs text-muted-foreground">No listed skill evidence found.</span>}</div></div><div><p className="mb-1.5 text-xs font-medium text-muted-foreground">AREAS TO REVIEW</p><div className="flex flex-wrap gap-1.5">{role.skill_gaps.length ? role.skill_gaps.map((skill) => <Badge key={skill} variant="secondary">{skill}</Badge>) : <span className="text-xs text-muted-foreground">No skill gaps identified from available data.</span>}</div></div>{role.requested_skills.length === 0 && <p className="text-xs text-muted-foreground">No recognized technical skills were found in this description.</p>}</div></section>)}<p className="text-xs leading-relaxed text-muted-foreground">{result.evidence_note}</p></CardContent>
            </Card>

            <Card><CardHeader><CardTitle className="flex items-center gap-2"><BookOpen className="h-4 w-4 text-primary" />Learning priorities</CardTitle><CardDescription>Skills missing from your profile that recur across selected roles.</CardDescription></CardHeader><CardContent>{result.learning_priorities.length ? <div className="space-y-3">{result.learning_priorities.map((item) => <div key={item.skill} className="flex gap-3 rounded-xl border p-4"><div className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-primary/10"><BookOpen className="h-4 w-4 text-primary" /></div><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><h3 className="text-sm font-medium">{item.skill}</h3><Badge variant={item.priority === "High" ? "default" : "secondary"}>{item.priority} priority</Badge><span className="text-xs text-muted-foreground">{item.appears_in_roles} {item.appears_in_roles === 1 ? "role" : "roles"}</span></div><p className="mt-1 text-sm text-muted-foreground">{item.next_step}</p></div></div>)}</div> : <p className="rounded-lg border border-dashed p-5 text-sm text-muted-foreground">No skill gaps found in the available role data. Keep your profile and resume current to improve this analysis.</p>}</CardContent></Card>

            <Card><CardHeader><CardTitle className="flex items-center gap-2"><CircleHelp className="h-4 w-4 text-primary" />Interview practice</CardTitle><CardDescription>Use these prompts to prepare specific examples and honest reflections.</CardDescription></CardHeader><CardContent>{result.interview_questions.length ? <ol className="space-y-3">{result.interview_questions.map((item, index) => <li key={`${item.focus}-${index}`} className="flex gap-3 rounded-xl border p-4"><span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-muted text-xs font-medium">{index + 1}</span><div><p className="text-sm leading-relaxed">{item.question}</p><p className="mt-2 text-xs capitalize text-muted-foreground">{item.type} · {item.focus}</p></div></li>)}</ol> : <p className="text-sm text-muted-foreground">Add a role with skill requirements to create interview practice prompts.</p>}</CardContent></Card>
          </>}
        </div>
      </form>

      {result && result.recommended_roles.length > 0 && <Card><CardHeader><CardTitle>Roles to explore</CardTitle><CardDescription>Your saved opportunities with the strongest current relevance scores.</CardDescription></CardHeader><CardContent className="grid gap-3 md:grid-cols-2">{result.recommended_roles.map((role) => <a key={role.id} href={role.original_application_url} target="_blank" rel="noreferrer" className="group flex items-center justify-between gap-3 rounded-xl border p-4 transition-colors hover:border-primary/40 hover:bg-accent/40"><span className="min-w-0"><span className="block truncate text-sm font-medium">{role.title}</span><span className="block truncate text-xs text-muted-foreground">{role.company}</span></span><span className="flex shrink-0 items-center gap-2">{role.match_score != null && <Badge variant="outline">{role.match_score}%</Badge>}<ArrowUpRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" /></span></a>)}</CardContent></Card>}
      <p className="text-center text-xs text-muted-foreground">Want to review or update your source data? Visit <Link href="/profile" className="text-primary underline underline-offset-2">Career Profile</Link> or <Link href="/resume-studio" className="text-primary underline underline-offset-2">Resume Studio</Link>.</p>
    </div>
  )
}
