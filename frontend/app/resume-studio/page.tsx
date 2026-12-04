"use client"

import { useEffect, useState } from "react"
import { api } from "@/lib/api"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import Link from "next/link"
import { Upload, FileText, CheckCircle2, AlertCircle, Clock } from "lucide-react"

type Resume = {
  id: string
  original_filename: string
  content_type: string
  file_size_bytes: number
  parsing_status: string
  parsed_at: string | null
  created_at: string
}

export default function ResumeStudioPage() {
  const [resume, setResume] = useState<Resume | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const res = await api.get<Resume>("/resumes/me")
        if (!cancelled) setResume(res.data)
      } catch (err: any) {
        if (!cancelled && err.response?.status !== 404) setError("Unable to load resume.")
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
        <h1 className="text-2xl font-semibold">Resume Studio</h1>
        <Card className="p-6">
          <CardHeader>
            <CardTitle>Master Resume</CardTitle>
          </CardHeader>
          <CardContent className="flex items-center gap-4">
            <Skeleton className="h-8 w-8" />
            <div className="space-y-1">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Resume Studio</h1>
          <p className="text-muted-foreground">
            Your master resume is the verified source of truth for all tailored resumes.
          </p>
        </div>
        <Link href="/resume-studio/upload" className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 text-sm font-medium">
          Upload Resume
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
            <FileText className="h-4 w-4" /> Master Resume
          </CardTitle>
          <CardDescription>Uploaded file and parsed information</CardDescription>
        </CardHeader>
        <CardContent>
          {!resume ? (
            <div className="text-center py-10 text-muted-foreground">
              <Upload className="mx-auto h-8 w-8 mb-2 opacity-50" />
              <p className="text-sm">No master resume uploaded yet.</p>
              <p className="text-xs mt-1">
                Upload a PDF or DOCX to extract your skills, experience, and education.
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-3">
              <div className="col-span-1 md:col-span-2">
                <p className="font-medium">{resume.original_filename}</p>
                <p className="text-xs text-muted-foreground">
                  {resume.content_type} • {(resume.file_size_bytes / 1024).toFixed(1)} KB
                </p>
              </div>
              <div>
                <Badge
                  variant={
                    resume.parsing_status === "completed"
                      ? "default"
                      : resume.parsing_status === "failed"
                        ? "destructive"
                        : "secondary"
                  }
                >
                  {resume.parsing_status}
                </Badge>
              </div>
              <div className="text-right">
                <p className="text-sm font-medium">
                  {resume.parsed_at ? new Date(resume.parsed_at).toLocaleDateString() : "—"}
                </p>
                <p className="text-xs text-muted-foreground">Parsed</p>
              </div>
            </div>
          )}
        </CardContent>
        <CardFooter className="flex items-center gap-3">
          {resume && resume.parsing_status === "completed" && (
            <Link href="/resume-studio/review" className="text-xs text-primary underline underline-offset-4 hover:decoration-primary">
              Review extracted data <span aria-hidden="true">→</span>
            </Link>
          )}
          {resume && resume.parsing_status === "failed" && (
            <div className="flex items-center gap-2 text-xs text-destructive">
              <AlertCircle className="h-3 w-3" /> Parsing failed. Re-upload to retry.
            </div>
          )}
          {resume && resume.parsing_status === "pending" && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Clock className="h-3 w-3 animate-spin" /> Parsing…
            </div>
          )}
        </CardFooter>
      </Card>
    </div>
  )
}
