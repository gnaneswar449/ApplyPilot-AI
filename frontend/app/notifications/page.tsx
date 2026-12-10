"use client"

import Link from "next/link"
import { useCallback, useEffect, useState } from "react"
import { Bell, CheckCheck, ExternalLink, Inbox } from "lucide-react"
import { api } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

type NotificationItem = {
  id: string
  title: string
  message: string
  action_url: string | null
  read_at: string | null
  created_at: string
}

export default function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [inAppEnabled, setInAppEnabled] = useState(true)
  const [emailEnabled, setEmailEnabled] = useState(true)
  const [preferenceMessage, setPreferenceMessage] = useState("")

  const load = useCallback(async () => {
    try {
      const response = await api.get("/notifications/", { params: { limit: 100, unread_only: unreadOnly } })
      setError("")
      setItems(response.data.items || [])
      setUnreadCount(response.data.unread_count || 0)
    } catch {
      setError("Unable to load notifications. Please try again.")
    } finally {
      setLoading(false)
    }
  }, [unreadOnly])

  useEffect(() => {
    let active = true
    api.get("/notifications/", { params: { limit: 100, unread_only: unreadOnly } }).then(({ data }) => {
      if (!active) return
      setError(""); setItems(data.items || []); setUnreadCount(data.unread_count || 0)
    }).catch(() => { if (active) setError("Unable to load notifications. Please try again.") })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [unreadOnly])

  useEffect(() => {
    api.get("/users/preferences").then(({ data }) => {
      setInAppEnabled(data.in_app_notifications ?? true)
      setEmailEnabled(data.email_notifications ?? true)
    }).catch(() => undefined)
  }, [])

  async function markRead(id: string) {
    await api.post(`/notifications/${id}/read`)
    await load()
  }

  async function markAllRead() {
    await api.post("/notifications/read-all")
    await load()
  }

  async function savePreferences() {
    setPreferenceMessage("")
    try {
      await api.put("/users/preferences", { in_app_notifications: inAppEnabled, email_notifications: emailEnabled })
      setPreferenceMessage("Notification preferences saved.")
      if (!inAppEnabled) setUnreadCount(0)
    } catch {
      setPreferenceMessage("Could not save preferences. Please try again.")
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2 text-primary"><Bell className="h-5 w-5" /><span className="text-sm font-medium">Your activity feed</span></div>
          <h1 className="text-3xl font-semibold tracking-tight">Notifications</h1>
          <p className="mt-1 text-muted-foreground">Deadline reminders, opportunity digests, and application updates.</p>
        </div>
        <div className="flex gap-2">
          <Button variant={unreadOnly ? "default" : "outline"} onClick={() => setUnreadOnly(!unreadOnly)}>{unreadOnly ? "Showing unread" : `Unread${unreadCount ? ` (${unreadCount})` : ""}`}</Button>
          <Button variant="outline" onClick={markAllRead} disabled={!unreadCount}><CheckCheck className="mr-2 h-4 w-4" />Mark all read</Button>
        </div>
      </div>

      {error && <div role="alert" className="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">{error}</div>}

      <Card>
        <CardHeader><CardTitle className="text-base">Delivery preferences</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-3">
            <label className="flex items-center gap-3 text-sm"><input type="checkbox" className="h-4 w-4 accent-primary" checked={inAppEnabled} onChange={(event) => setInAppEnabled(event.target.checked)} />In-app notifications</label>
            <label className="flex items-center gap-3 text-sm"><input type="checkbox" className="h-4 w-4 accent-primary" checked={emailEnabled} onChange={(event) => setEmailEnabled(event.target.checked)} />Daily digest email when SMTP is configured</label>
            {preferenceMessage && <p role="status" className="text-xs text-muted-foreground">{preferenceMessage}</p>}
          </div>
          <Button variant="outline" onClick={savePreferences}>Save preferences</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">{unreadOnly ? "Unread" : "Recent"} notifications <span className="ml-1 text-sm font-normal text-muted-foreground">{unreadCount} unread</span></CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {loading ? <p className="py-8 text-center text-sm text-muted-foreground">Loading your notifications…</p> : items.length === 0 ? (
            <div className="py-12 text-center"><Inbox className="mx-auto mb-3 h-9 w-9 text-muted-foreground/60" /><p className="font-medium">You’re all caught up</p><p className="mt-1 text-sm text-muted-foreground">New reminders and digests will appear here.</p></div>
          ) : items.map((item) => (
            <article key={item.id} className={`rounded-xl border p-4 transition-colors ${item.read_at ? "bg-background" : "border-primary/30 bg-primary/[0.035]"}`}>
              <div className="flex items-start gap-3">
                <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${item.read_at ? "bg-muted" : "bg-primary"}`} aria-label={item.read_at ? "Read" : "Unread"} />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-start justify-between gap-2"><h2 className="font-medium">{item.title}</h2><time className="text-xs text-muted-foreground" dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></div>
                  <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{item.message}</p>
                  <div className="mt-3 flex items-center gap-3">
                    {item.action_url && <Link href={item.action_url} className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline">Review <ExternalLink className="h-3.5 w-3.5" /></Link>}
                    {!item.read_at && <button onClick={() => markRead(item.id)} className="text-sm text-muted-foreground hover:text-foreground">Mark as read</button>}
                  </div>
                </div>
              </div>
            </article>
          ))}
        </CardContent>
      </Card>
    </div>
  )
}
