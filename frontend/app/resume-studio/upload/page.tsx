"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { upload } from "@vercel/blob/client"
import { api, getApiErrorMessage } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { AlertTriangle, FileText, LoaderCircle } from "lucide-react"
import Link from "next/link"

export default function UploadPage() {
  const router = useRouter()
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | undefined>(undefined)
  const maxFileSizeBytes = 10 * 1024 * 1024
  const usePrivateBlobUpload = process.env.NEXT_PUBLIC_RESUME_UPLOAD_MODE === "vercel_blob"
  const fileIsSupported = Boolean(file && /\.(pdf|docx)$/i.test(file.name) && file.size > 0 && file.size <= maxFileSizeBytes)

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0] ?? null
    setFile(f)
    setError("")
    if (f && !/\.(pdf|docx)$/i.test(f.name)) {
      setError("Please upload a PDF or DOCX file.")
    } else if (f && f.size > maxFileSizeBytes) {
      setError("The selected file is larger than the 10 MB limit.")
    } else if (f && f.size === 0) {
      setError("The selected file is empty.")
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || !fileIsSupported) return
    setLoading(true)
    setError("")
    try {
      if (usePrivateBlobUpload) {
        const currentUser = await api.get("/auth/me")
        const accessToken = localStorage.getItem("access_token")
        if (!accessToken) throw new Error("Sign in before uploading a resume.")

        const extension = file.name.split(".").pop()?.toLowerCase()
        if (extension !== "pdf" && extension !== "docx") {
          throw new Error("Please upload a PDF or DOCX file.")
        }
        const pathname = `resumes/${currentUser.data.id}/${crypto.randomUUID()}.${extension}`
        const blob = await upload(pathname, file, {
          access: "private",
          handleUploadUrl: "/api/resumes/upload",
          clientPayload: JSON.stringify({ accessToken }),
        })
        await api.post("/resumes/upload-from-blob", {
          pathname: blob.pathname,
          original_filename: file.name,
        })
      } else {
        const formData = new FormData()
        formData.append("file", file)
        await api.post("/resumes/upload", formData)
      }
      router.push("/resume-studio")
      router.refresh()
    } catch (err: any) {
      setError(getApiErrorMessage(err, "Upload failed. Please try again."))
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
            Supported formats: PDF, DOCX. Maximum file size: 10 MB.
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
                className="block w-full cursor-pointer text-sm text-muted-foreground file:mr-4 file:cursor-pointer file:rounded-md file:border-0 file:bg-primary file:px-4 file:py-2 file:text-sm file:font-semibold file:text-primary-foreground hover:file:bg-primary/90"
              />
              {file && (
                <p className="text-xs text-muted-foreground flex items-center gap-2">
                  <FileText className="h-3 w-3" /> {file.name} • {(file.size / 1024).toFixed(1)} KB
                </p>
              )}
            </div>
            <Button type="submit" className="w-full" disabled={loading || !fileIsSupported}>
              {loading ? <><LoaderCircle className="mr-2 h-4 w-4 animate-spin" />Uploading and reading resume…</> : "Upload & Parse Resume"}
            </Button>
          </form>
        </CardContent>
        <CardFooter>
          <p className="text-xs text-muted-foreground">
            Your file is stored with your account and parsed before use. Scanned PDFs are read with OCR;
            review the extracted text and skills before using them in an application.
          </p>
        </CardFooter>
      </Card>
    </div>
  )
}
