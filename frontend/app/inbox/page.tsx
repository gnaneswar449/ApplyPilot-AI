"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { Activity, AlertCircle, ChevronLeft, ChevronRight, RefreshCw, Search, SlidersHorizontal } from "lucide-react"
import { api } from "@/lib/api"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"

type Opportunity = {
  id: string
  title: string
  company: string
  location: string
  work_mode: string
  employment_type: string
  source_platform: string
  original_application_url: string
  posted_date: string | null
  last_verified_date: string | null
  freshness_status: "fresh" | "stale" | "unknown"
  is_duplicate: boolean
  duplicate_of_id: string | null
  match_score: number | null
  match_explanation: string | null
  score_breakdown: Record<string, number>
  eligibility_status: "eligible" | "needs_review" | "ineligible"
}

type OpportunityPage = {
  items: Opportunity[]
  total: number
  limit: number
  offset: number
}

const PAGE_SIZE = 20
const inputClass = "h-10 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"

export default function InboxPage() {
  const router = useRouter()
  const [opportunities, setOpportunities] = useState<Opportunity[]>([])
  const [sourceOptions, setSourceOptions] = useState<string[]>([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [query, setQuery] = useState("")
  const [company, setCompany] = useState("")
  const [location, setLocation] = useState("")
  const [source, setSource] = useState("")
  const [workMode, setWorkMode] = useState("")
  const [employmentType, setEmploymentType] = useState("")
  const [freshness, setFreshness] = useState("")
  const [minimumScore, setMinimumScore] = useState("")
  const [eligibility, setEligibility] = useState("")
  const [sort, setSort] = useState("recent")
  const [includeDuplicates, setIncludeDuplicates] = useState(false)
  const [loading, setLoading] = useState(true)
  const [fetching, setFetching] = useState(false)
  const [error, setError] = useState("")
  const [syncing, setSyncing] = useState("")
  const [syncNotice, setSyncNotice] = useState("")
  const [tags, setTags] = useState("")
  const [feedSearch, setFeedSearch] = useState("")
  const [wwrCategory, setWwrCategory] = useState("")
  const [preparingId, setPreparingId] = useState("")
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    api.get("/connectors").then((response) => {
      if (!cancelled) {
        setSourceOptions((response.data || []).filter((connector: { is_active: boolean }) => connector.is_active).map((connector: { display_name: string }) => connector.display_name))
      }
    }).catch(() => undefined)
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    let cancelled = false
    const timer = window.setTimeout(async () => {
      setFetching(true)
      setError("")
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset), sort })
      if (query.trim()) params.set("q", query.trim())
      if (company.trim()) params.set("company", company.trim())
      if (location.trim()) params.set("location", location.trim())
      if (source) params.set("source", source)
      if (workMode) params.set("work_mode", workMode)
      if (employmentType) params.set("employment_type", employmentType)
      if (freshness) params.set("freshness", freshness)
      if (minimumScore) params.set("minimum_score", minimumScore)
      if (eligibility) params.set("eligibility", eligibility)
      if (includeDuplicates) params.set("include_duplicates", "true")

      try {
        const response = await api.get<OpportunityPage>(`/opportunities/?${params.toString()}`)
        if (!cancelled) {
          setOpportunities(response.data.items || [])
          setTotal(response.data.total || 0)
        }
      } catch {
        if (!cancelled) setError("Unable to load opportunities. Try again in a moment.")
      } finally {
        if (!cancelled) {
          setFetching(false)
          setLoading(false)
        }
      }
    }, query ? 250 : 0)

    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [query, company, location, source, workMode, employmentType, freshness, minimumScore, eligibility, sort, includeDuplicates, offset, reloadKey])

  async function syncRemoteOk() {
    setSyncing("remote_ok")
    setError("")
    setSyncNotice("")
    try {
      const normalizedTags = tags.split(",").map((tag) => tag.trim()).filter(Boolean)
      const response = await api.post("/connectors/remote_ok/sync", normalizedTags.length ? { tags: normalizedTags } : {})
      setOffset(0)
      setReloadKey((value) => value + 1)
      setSyncNotice(`Remote OK: ${response.data.created_count} new jobs added; ${response.data.updated_count} existing jobs refreshed.`)
    } catch {
      setError("Remote OK could not be synced. Check your connection and try again.")
    } finally {
      setSyncing("")
    }
  }

  async function syncPublicFeed(connector: "jobicy" | "we_work_remotely") {
    setSyncing(connector)
    setError("")
    setSyncNotice("")
    try {
      const payload = connector === "we_work_remotely"
        ? { category: wwrCategory, search: feedSearch }
        : { search: feedSearch }
      const response = await api.post(`/connectors/${connector}/sync`, payload)
      setOffset(0)
      setReloadKey(value => value + 1)
      setSyncNotice(`${response.data.display_name || (connector === "jobicy" ? "Jobicy" : "We Work Remotely")}: ${response.data.created_count} new listings added; ${response.data.updated_count} existing listings refreshed.`)
    } catch (err: any) {
      setError(err.response?.data?.detail || "The public job feed could not be synced. Try again later.")
    } finally {
      setSyncing("")
    }
  }

  async function prepareApplication(opportunityId: string) {
    setPreparingId(opportunityId)
    setError("")
    try {
      const response = await api.post<{ id: string }>("/applications/", { opportunity_id: opportunityId })
      router.push(`/applications/${response.data.id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not prepare this application packet.")
    } finally {
      setPreparingId("")
    }
  }

  function clearFilters() {
    setQuery("")
    setCompany("")
    setLocation("")
    setSource("")
    setWorkMode("")
    setEmploymentType("")
    setFreshness("")
    setMinimumScore("")
    setEligibility("")
    setSort("recent")
    setIncludeDuplicates(false)
    setOffset(0)
  }

  function changeFilter(setter: (value: string) => void, value: string) {
    setter(value)
    setOffset(0)
  }

  const firstResult = total === 0 ? 0 : offset + 1
  const lastResult = Math.min(offset + opportunities.length, total)

  if (loading && opportunities.length === 0) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">Opportunity Inbox</h1>
        <Card>
          <CardHeader><CardTitle>Loading your inbox</CardTitle><CardDescription>Getting your latest opportunities…</CardDescription></CardHeader>
          <CardContent className="space-y-3"><Skeleton className="h-10 w-full" /><Skeleton className="h-8 w-full" /><Skeleton className="h-8 w-full" /></CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="mb-1 text-sm font-medium text-primary">YOUR OPPORTUNITY PIPELINE</p>
          <h1 className="text-3xl font-semibold tracking-tight">Opportunity Inbox</h1>
          <p className="mt-2 text-muted-foreground">Search, compare, and revisit jobs collected from your sources.</p>
          <p className="mt-1 text-xs text-muted-foreground">Match scores use the profile details you provide; confirm requirements on the original listing.</p>
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:w-[34rem] lg:grid-cols-3">
          <div className="flex gap-2 sm:col-span-2 lg:col-span-3"><input aria-label="Feed search filter" value={feedSearch} onChange={event => setFeedSearch(event.target.value)} placeholder="Optional feed search: python, design" className={inputClass}/><input aria-label="Remote OK tags" value={tags} onChange={(event) => setTags(event.target.value)} placeholder="Remote OK tags" className={inputClass}/></div>
          <button type="button" onClick={syncRemoteOk} disabled={!!syncing} className="inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"><RefreshCw className={`h-4 w-4 ${syncing === "remote_ok" ? "animate-spin" : ""}`} />{syncing === "remote_ok" ? "Syncing…" : "Sync Remote OK"}</button>
          <button type="button" onClick={() => syncPublicFeed("jobicy")} disabled={!!syncing} className="inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md border px-4 text-sm font-medium hover:bg-accent disabled:cursor-not-allowed disabled:opacity-60"><RefreshCw className={`h-4 w-4 ${syncing === "jobicy" ? "animate-spin" : ""}`} />{syncing === "jobicy" ? "Syncing…" : "Sync Jobicy"}</button>
          <div className="flex gap-2"><select aria-label="We Work Remotely category" value={wwrCategory} onChange={event => setWwrCategory(event.target.value)} className={`${inputClass} min-w-0`}><option value="">All WWR roles</option><option value="support">Customer support</option><option value="product">Product</option><option value="full-stack">Full-stack</option><option value="backend">Back-end</option><option value="frontend">Front-end</option><option value="programming">Programming</option><option value="sales-marketing">Sales & marketing</option><option value="management-finance">Management & finance</option><option value="design">Design</option><option value="devops">DevOps</option><option value="other">Other</option></select><button type="button" onClick={() => syncPublicFeed("we_work_remotely")} disabled={!!syncing} className="inline-flex h-10 shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-md border px-3 text-sm font-medium hover:bg-accent disabled:cursor-not-allowed disabled:opacity-60"><RefreshCw className={`h-4 w-4 ${syncing === "we_work_remotely" ? "animate-spin" : ""}`} />{syncing === "we_work_remotely" ? "Syncing…" : "Sync WWR"}</button></div>
        </div>
      </div>

      {syncNotice && <div role="status" className="rounded-lg border border-green-500/20 bg-green-500/10 p-4 text-sm text-green-700 dark:text-green-300">{syncNotice}</div>}
      {error && <div role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-4 text-sm text-destructive">{error}</div>}

      <Card>
        <CardHeader className="pb-4">
          <CardTitle className="flex items-center gap-2 text-lg"><SlidersHorizontal className="h-4 w-4" /> Find the right role</CardTitle>
          <CardDescription>Filters apply to your saved listings. Duplicate roles stay hidden unless you choose to show them.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <label className="relative sm:col-span-2 xl:col-span-2">
              <span className="sr-only">Search jobs</span><Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <input value={query} onChange={(event) => changeFilter(setQuery, event.target.value)} placeholder="Search title, company, location, or description" className={`${inputClass} pl-9`} />
            </label>
            <label><span className="sr-only">Company</span><input value={company} onChange={(event) => changeFilter(setCompany, event.target.value)} placeholder="Company" className={inputClass} /></label>
            <label><span className="sr-only">Location</span><input value={location} onChange={(event) => changeFilter(setLocation, event.target.value)} placeholder="Location" className={inputClass} /></label>
            <label><span className="sr-only">Source</span><select value={source} onChange={(event) => changeFilter(setSource, event.target.value)} className={inputClass}><option value="">All sources</option>{sourceOptions.map((sourceName) => <option key={sourceName} value={sourceName}>{sourceName}</option>)}</select></label>
            <label><span className="sr-only">Work mode</span><select value={workMode} onChange={(event) => changeFilter(setWorkMode, event.target.value)} className={inputClass}><option value="">Any work mode</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option></select></label>
            <label><span className="sr-only">Employment type</span><select value={employmentType} onChange={(event) => changeFilter(setEmploymentType, event.target.value)} className={inputClass}><option value="">Any employment type</option><option value="full-time">Full-time</option><option value="part-time">Part-time</option><option value="contract">Contract</option><option value="internship">Internship</option></select></label>
            <label><span className="sr-only">Listing freshness</span><select value={freshness} onChange={(event) => changeFilter(setFreshness, event.target.value)} className={inputClass}><option value="">Any freshness</option><option value="fresh">Verified within 7 days</option><option value="stale">Needs refresh</option><option value="unknown">Not verified</option></select></label>
            <label><span className="sr-only">Minimum match score</span><select value={minimumScore} onChange={(event) => changeFilter(setMinimumScore, event.target.value)} className={inputClass}><option value="">Profile minimum score</option><option value="40">At least 40%</option><option value="60">At least 60%</option><option value="80">At least 80%</option></select></label>
            <label><span className="sr-only">Eligibility status</span><select value={eligibility} onChange={(event) => changeFilter(setEligibility, event.target.value)} className={inputClass}><option value="">Recommended and review</option><option value="eligible">Eligible by preferences</option><option value="needs_review">Needs profile review</option><option value="ineligible">Excluded by preferences</option></select></label>
            <label><span className="sr-only">Sort opportunities</span><select value={sort} onChange={(event) => changeFilter(setSort, event.target.value)} className={inputClass}><option value="recent">Recently posted</option><option value="match">Best match</option><option value="oldest">Oldest posted</option><option value="verified">Recently verified</option><option value="company">Company A–Z</option><option value="title">Role A–Z</option></select></label>
          </div>
          <div className="flex flex-col gap-3 border-t pt-4 sm:flex-row sm:items-center sm:justify-between">
            <label className="flex items-center gap-2 text-sm text-muted-foreground"><input type="checkbox" checked={includeDuplicates} onChange={(event) => { setIncludeDuplicates(event.target.checked); setOffset(0) }} className="h-4 w-4 rounded border-input accent-primary" />Show detected duplicates</label>
            <button type="button" onClick={clearFilters} className="self-start text-sm font-medium text-primary hover:underline sm:self-auto">Clear filters</button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div><CardTitle className="flex items-center gap-2 text-lg"><Activity className="h-4 w-4" /> Opportunities</CardTitle><CardDescription>{total.toLocaleString()} {total === 1 ? "role" : "roles"} match your current view</CardDescription></div>
          <span aria-live="polite" className="text-sm text-muted-foreground">{fetching ? "Updating results…" : total > 0 ? `Showing ${firstResult}–${lastResult} of ${total}` : ""}</span>
        </CardHeader>
        <CardContent>
          {opportunities.length === 0 ? (
            <div className="py-12 text-center text-muted-foreground">
              <AlertCircle className="mx-auto mb-3 h-8 w-8 opacity-50" />
              <p className="font-medium text-foreground">{total === 0 && (query || company || location || source || workMode || employmentType || freshness || minimumScore || eligibility) ? "No roles match these filters" : "Your inbox is ready for its first roles"}</p>
              <p className="mt-1 text-sm">{total === 0 && (query || company || location || source || workMode || employmentType || freshness || minimumScore || eligibility) ? "Try widening your search or clearing some filters." : "Sync Remote OK above to bring in current remote opportunities."}</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader><TableRow><TableHead>Role</TableHead><TableHead>Company</TableHead><TableHead>Location</TableHead><TableHead>Match</TableHead><TableHead>Eligibility</TableHead><TableHead>Work mode</TableHead><TableHead>Source & freshness</TableHead><TableHead>Apply</TableHead></TableRow></TableHeader>
                <TableBody>
                  {opportunities.map((opp) => (
                    <TableRow key={opp.id} id={`opportunity-${opp.id}`}>
                      <TableCell className="min-w-48 font-medium"><div>{opp.title}</div>{opp.is_duplicate && <Badge variant="secondary" className="mt-1" title={opp.duplicate_of_id ? `Duplicate of ${opp.duplicate_of_id}` : undefined}>Duplicate</Badge>}</TableCell>
                      <TableCell>{opp.company}</TableCell><TableCell>{opp.location}</TableCell>
                      <TableCell title={opp.match_explanation || undefined}><Badge variant={opp.match_score != null && opp.match_score >= 80 ? "default" : "outline"}>{opp.match_score == null ? "Add profile" : `${opp.match_score}%`}</Badge></TableCell>
                      <TableCell><Badge variant={opp.eligibility_status === "eligible" ? "secondary" : opp.eligibility_status === "ineligible" ? "destructive" : "outline"}>{opp.eligibility_status.replaceAll("_", " ")}</Badge></TableCell>
                      <TableCell className="capitalize">{opp.work_mode}</TableCell>
                      <TableCell><div className="flex flex-col items-start gap-1"><Badge variant="outline">{opp.source_platform}</Badge><span className={`text-xs ${opp.freshness_status === "stale" ? "text-amber-600 dark:text-amber-400" : "text-muted-foreground"}`}>{opp.freshness_status === "fresh" ? "Verified recently" : opp.freshness_status === "stale" ? "Needs refresh" : "Not verified"}</span></div></TableCell>
                      <TableCell><div className="flex items-center gap-3"><Link href={opp.original_application_url} target="_blank" rel="noopener noreferrer" className="text-sm font-medium text-primary underline underline-offset-4">Source</Link><button type="button" onClick={() => prepareApplication(opp.id)} disabled={preparingId === opp.id} className="whitespace-nowrap rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground disabled:opacity-50">{preparingId === opp.id ? "Preparing…" : "Prepare"}</button></div></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
          <div className="mt-5 flex items-center justify-between border-t pt-4">
            <button type="button" onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} disabled={offset === 0 || fetching} className="inline-flex h-9 items-center gap-1 rounded-md border px-3 text-sm disabled:opacity-40"><ChevronLeft className="h-4 w-4" />Previous</button>
            <span className="text-xs text-muted-foreground">Page {Math.floor(offset / PAGE_SIZE) + 1} of {Math.max(1, Math.ceil(total / PAGE_SIZE))}</span>
            <button type="button" onClick={() => setOffset(offset + PAGE_SIZE)} disabled={offset + PAGE_SIZE >= total || fetching} className="inline-flex h-9 items-center gap-1 rounded-md border px-3 text-sm disabled:opacity-40">Next<ChevronRight className="h-4 w-4" /></button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
