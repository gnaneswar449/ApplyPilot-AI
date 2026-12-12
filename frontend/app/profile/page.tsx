"use client"

import { useEffect, useState } from "react"
import { Check, LoaderCircle, Save, UserRound } from "lucide-react"
import { api } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type ProfileForm = {
  full_name: string
  phone: string
  location: string
  summary: string
  skills: string
  programming_languages: string
  frameworks: string
  certifications: string
}

type PreferencesForm = {
  preferred_job_titles: string
  target_industries: string
  preferred_locations: string
  remote_preference: string
  employment_type: string
  experience_level: string
  min_salary: string
  max_salary: string
  work_authorization: string
  excluded_roles: string
  excluded_companies: string
  preferred_sources: string
  min_match_score: string
  email_notifications: boolean
  in_app_notifications: boolean
}

const emptyProfile: ProfileForm = {
  full_name: "", phone: "", location: "", summary: "", skills: "",
  programming_languages: "", frameworks: "", certifications: "",
}

const emptyPreferences: PreferencesForm = {
  preferred_job_titles: "", target_industries: "", preferred_locations: "",
  remote_preference: "any", employment_type: "", experience_level: "",
  min_salary: "", max_salary: "", work_authorization: "", excluded_roles: "",
  excluded_companies: "", preferred_sources: "remote_ok, jobicy, we_work_remotely",
  min_match_score: "0", email_notifications: true, in_app_notifications: true,
}

function listToText(value: unknown): string {
  return Array.isArray(value) ? value.filter((item) => typeof item === "string").join(", ") : ""
}

function textToList(value: string): string[] {
  return value.split(",").map((item) => item.trim()).filter(Boolean)
}

function numberOrNull(value: string): number | null {
  if (!value.trim()) return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

export default function CareerProfilePage() {
  const [profile, setProfile] = useState<ProfileForm>(emptyProfile)
  const [preferences, setPreferences] = useState<PreferencesForm>(emptyPreferences)
  const [email, setEmail] = useState("")
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState("")
  const [error, setError] = useState("")

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const [userResult, profileResult, preferencesResult] = await Promise.all([
          api.get("/users/me"),
          api.get("/users/profile").catch(() => ({ data: {} })),
          api.get("/users/preferences").catch(() => ({ data: {} })),
        ])
        if (cancelled) return
        const user = userResult.data ?? {}
        const savedProfile = profileResult.data ?? {}
        const savedPreferences = preferencesResult.data ?? {}
        setEmail(user.email ?? "")
        setProfile({
          full_name: savedProfile.full_name ?? user.full_name ?? "",
          phone: savedProfile.phone ?? "",
          location: savedProfile.location ?? "",
          summary: savedProfile.summary ?? "",
          skills: listToText(savedProfile.skills),
          programming_languages: listToText(savedProfile.programming_languages),
          frameworks: listToText(savedProfile.frameworks),
          certifications: listToText(savedProfile.certifications),
        })
        setPreferences({
          ...emptyPreferences,
          ...Object.fromEntries(Object.entries(savedPreferences).filter(([, value]) => value !== null && value !== undefined)),
          preferred_job_titles: listToText(savedPreferences.preferred_job_titles),
          target_industries: listToText(savedPreferences.target_industries),
          preferred_locations: listToText(savedPreferences.preferred_locations),
          excluded_roles: listToText(savedPreferences.excluded_roles),
          excluded_companies: listToText(savedPreferences.excluded_companies),
          preferred_sources: listToText(savedPreferences.preferred_sources) || emptyPreferences.preferred_sources,
          remote_preference: savedPreferences.remote_preference ?? "any",
          min_salary: savedPreferences.min_salary == null ? "" : String(savedPreferences.min_salary),
          max_salary: savedPreferences.max_salary == null ? "" : String(savedPreferences.max_salary),
          min_match_score: String(savedPreferences.min_match_score ?? 0),
          email_notifications: savedPreferences.email_notifications ?? true,
          in_app_notifications: savedPreferences.in_app_notifications ?? true,
        })
      } catch {
        if (!cancelled) setError("Your profile could not be loaded. Please refresh and try again.")
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    load()
    return () => { cancelled = true }
  }, [])

  function updateProfile(field: keyof ProfileForm, value: string) {
    setProfile((current) => ({ ...current, [field]: value }))
  }

  function updatePreference(field: keyof PreferencesForm, value: string | boolean) {
    setPreferences((current) => ({ ...current, [field]: value }))
  }

  async function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setMessage("")
    setError("")
    try {
      await Promise.all([
        api.patch("/users/me", { full_name: profile.full_name.trim() || null }),
        api.put("/users/profile", {
          full_name: profile.full_name.trim() || null,
          phone: profile.phone.trim() || null,
          location: profile.location.trim() || null,
          summary: profile.summary.trim() || null,
          skills: textToList(profile.skills),
          programming_languages: textToList(profile.programming_languages),
          frameworks: textToList(profile.frameworks),
          certifications: textToList(profile.certifications),
        }),
        api.put("/users/preferences", {
          preferred_job_titles: textToList(preferences.preferred_job_titles),
          target_industries: textToList(preferences.target_industries),
          preferred_locations: textToList(preferences.preferred_locations),
          remote_preference: preferences.remote_preference,
          employment_type: preferences.employment_type.trim() || null,
          experience_level: preferences.experience_level.trim() || null,
          min_salary: numberOrNull(preferences.min_salary),
          max_salary: numberOrNull(preferences.max_salary),
          work_authorization: preferences.work_authorization.trim() || null,
          excluded_roles: textToList(preferences.excluded_roles),
          excluded_companies: textToList(preferences.excluded_companies),
          preferred_sources: textToList(preferences.preferred_sources),
          min_match_score: Number(preferences.min_match_score) || 0,
          email_notifications: preferences.email_notifications,
          in_app_notifications: preferences.in_app_notifications,
        }),
      ])
      window.dispatchEvent(new Event("applypilot:profile-updated"))
      setMessage("Your profile and discovery preferences are saved.")
    } catch (saveError: any) {
      setError(saveError.response?.data?.detail || "We couldn't save your changes. Please check the fields and try again.")
    } finally {
      setSaving(false)
    }
  }

  const profileField = (field: keyof ProfileForm, label: string, placeholder: string) => (
    <div className="space-y-2">
      <Label htmlFor={field}>{label}</Label>
      <Input id={field} value={profile[field]} onChange={(event) => updateProfile(field, event.target.value)} placeholder={placeholder} className="h-10 rounded-lg" />
    </div>
  )

  const preferenceField = (field: keyof PreferencesForm, label: string, placeholder: string) => (
    <div className="space-y-2">
      <Label htmlFor={field}>{label}</Label>
      <Input id={field} value={String(preferences[field])} onChange={(event) => updatePreference(field, event.target.value)} placeholder={placeholder} className="h-10 rounded-lg" />
    </div>
  )

  if (loading) {
    return <div className="space-y-4"><div className="h-8 w-56 animate-pulse rounded bg-muted" /><div className="h-72 animate-pulse rounded-2xl bg-card shadow-sm" /></div>
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-blue-600">Personalize your search</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">Career profile</h1>
          <p className="mt-1 text-sm text-muted-foreground">Your background and preferences help ApplyPilot find roles worth your time.</p>
        </div>
        {email && <div className="flex items-center gap-2 text-sm text-muted-foreground"><UserRound className="h-4 w-4" />{email}</div>}
      </div>

      <form onSubmit={saveProfile} className="space-y-5">
        <div className="grid gap-5 xl:grid-cols-2">
          <Card className="rounded-2xl">
            <CardHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
              <CardTitle className="text-base">About you</CardTitle>
              <CardDescription>Use accurate details you’re comfortable sharing with employers.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 px-5 py-5 sm:grid-cols-2 sm:px-6">
              {profileField("full_name", "Full name", "Your name")}
              {profileField("phone", "Phone", "Optional")}
              {profileField("location", "Current location", "City, country")}
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="summary">Professional summary</Label>
                <textarea id="summary" value={profile.summary} onChange={(event) => updateProfile("summary", event.target.value)} placeholder="A short summary of your experience and the work you do best" rows={4} className="flex min-h-24 w-full resize-y rounded-lg border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" />
              </div>
            </CardContent>
          </Card>

          <Card className="rounded-2xl">
            <CardHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
              <CardTitle className="text-base">Skills & expertise</CardTitle>
              <CardDescription>Separate items with commas. These inform matching and resume guidance.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 px-5 py-5 sm:px-6">
              {profileField("skills", "Core skills", "Research, project management, communication")}
              {profileField("programming_languages", "Programming languages", "Python, TypeScript, SQL")}
              {profileField("frameworks", "Tools & frameworks", "FastAPI, React, PostgreSQL")}
              {profileField("certifications", "Certifications", "Name each certification")}
            </CardContent>
          </Card>

          <Card className="rounded-2xl">
            <CardHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
              <CardTitle className="text-base">Roles you want</CardTitle>
              <CardDescription>Set the direction for your opportunity feed.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 px-5 py-5 sm:grid-cols-2 sm:px-6">
              {preferenceField("preferred_job_titles", "Job titles", "Product analyst, data analyst")}
              {preferenceField("target_industries", "Industries", "Healthcare, finance, SaaS")}
              {preferenceField("preferred_locations", "Preferred locations", "Remote, Bengaluru, London")}
              <div className="space-y-2">
                <Label htmlFor="remote_preference">Work location</Label>
                <select id="remote_preference" value={preferences.remote_preference} onChange={(event) => updatePreference("remote_preference", event.target.value)} className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                  <option value="any">Any location type</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option>
                </select>
              </div>
              {preferenceField("employment_type", "Employment type", "Full-time, contract")}
              {preferenceField("experience_level", "Experience level", "Entry, mid, senior")}
              {preferenceField("work_authorization", "Work authorization", "Countries where you can work")}
              {preferenceField("excluded_roles", "Exclude job titles", "Roles you don't want")}
              {preferenceField("excluded_companies", "Exclude companies", "Companies to skip")}
              <div className="grid grid-cols-2 gap-3 sm:col-span-2">
                {preferenceField("min_salary", "Minimum salary", "Optional")}
                {preferenceField("max_salary", "Maximum salary", "Optional")}
              </div>
            </CardContent>
          </Card>

          <Card className="rounded-2xl">
            <CardHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
              <CardTitle className="text-base">Discovery controls</CardTitle>
              <CardDescription>Choose where to look and which updates you want to receive.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5 px-5 py-5 sm:px-6">
              {preferenceField("preferred_sources", "Sources", "remote_ok, jobicy, we_work_remotely")}
              <div className="space-y-2">
                <Label htmlFor="min_match_score">Minimum match score</Label>
                <select id="min_match_score" value={preferences.min_match_score} onChange={(event) => updatePreference("min_match_score", event.target.value)} className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                  <option value="0">Show all matches</option><option value="60">60% and above</option><option value="70">70% and above</option><option value="80">80% and above</option><option value="90">90% and above</option>
                </select>
              </div>
              <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-border/80 p-3.5">
                <input type="checkbox" checked={preferences.in_app_notifications} onChange={(event) => updatePreference("in_app_notifications", event.target.checked)} className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600" />
                <span><span className="block text-sm font-medium">In-app updates</span><span className="mt-0.5 block text-xs text-muted-foreground">Show new matches and application reminders in ApplyPilot.</span></span>
              </label>
              <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-border/80 p-3.5">
                <input type="checkbox" checked={preferences.email_notifications} onChange={(event) => updatePreference("email_notifications", event.target.checked)} className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600" />
                <span><span className="block text-sm font-medium">Email digests</span><span className="mt-0.5 block text-xs text-muted-foreground">Send periodic summaries when email delivery is configured.</span></span>
              </label>
            </CardContent>
          </Card>
        </div>

        {(message || error) && <p role={error ? "alert" : "status"} className={`rounded-lg border px-4 py-3 text-sm ${error ? "border-rose-200 bg-rose-50 text-rose-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"}`}>{message || error}</p>}
        <div className="flex flex-col-reverse gap-3 border-t border-border/80 pt-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-xs text-muted-foreground">Your information stays tied to your account and can be updated at any time.</p>
          <Button type="submit" disabled={saving} className="h-11 rounded-lg px-5 shadow-sm">
            {saving ? <LoaderCircle className="mr-2 h-4 w-4 animate-spin" /> : message ? <Check className="mr-2 h-4 w-4" /> : <Save className="mr-2 h-4 w-4" />}
            {saving ? "Saving profile…" : "Save profile"}
          </Button>
        </div>
      </form>
    </div>
  )
}
