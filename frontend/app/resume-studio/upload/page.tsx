"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { api } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { AlertTriangle, FileText, Upload } from "lucide-react"
import Link from "next/link"

export default function UploadPage() {
  const router = useRouter()
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | undefined>(undefined)

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0] ?? null
    setFile(f)
    setError("")
    if (f && !f.name.toLowerCase().endsWith(".pdf") && !f.name.toLowerCase().endsWith(".docx")) {
      setError("Please upload a PDF or DOCX file.")
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setLoading(true)
    setError("")
    const formData = new FormData()
    formData.append("file", file)
    try {
      const res = await api.post("/resumes/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      router.push("/resume-studio")
      router.refresh()
    } catch (err: any) {
      setError(err.response?.data?.detail || "Upload failed. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Upload Resume</h1>
          <p className="text-muted-foreground">
            Supported formats: PDF, DOCX. Max 10 MB.
          </p>
        </div>
        <Link href="/resume-studio" className="text-sm text-muted-foreground hover:underline">
          ← Back to Resume Studio
        </Link>
      </div>

      {error && (
        <div className="rounded-lg bg-destructive/10 p-4 text-sm text-destructive border border-destructive/20">
          <AlertTriangle className="mr-2 h-4 w-4" /> {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Select your master resume</CardTitle>
          <CardDescription>
            We&apos;ll extract your skills, experience, education, and projects for you to review.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="resume_file">Resume file</Label>
              <input
                id="resume_file"
                type="file"
                accept=".pdf,.docx"
                onChange={handleFileChange}
                className="block w-full text-sm text-muted-foreground file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-primary file:text-primary-foreground hover:file:bg-primary/90"
              />
              {file && (
                <p className="text-xs text-muted-foreground flex items-center gap-2">
                  <FileText className="h-3 w-3" /> {file.name} • {(file.size / 1024).toFixed(1)} KB
                </p>
              )}
            </div>
            <Button type="submit" className="w-full" disabled={loading || !file}>
              {loading ? "Uploading and parsing…" : "Upload & Parse Resume"}
            </Button>
          </form>
        </CardContent>
        <CardFooter>
          <p className="text-xs text-muted-foreground">
            Parsing is done locally on your file. You&apos;ll review and confirm the extracted
            information before it&apos;s saved as your master resume.
          </p>
        </CardFooter>
      </Card>
    </div>
  )
}
