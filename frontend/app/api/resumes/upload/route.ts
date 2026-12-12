import { handleUpload, type HandleUploadBody } from "@vercel/blob/client"
import { NextResponse } from "next/server"

const apiOrigin = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const maxResumeSizeBytes = 10 * 1024 * 1024
const allowedContentTypes = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
]

type UploadClientPayload = { accessToken?: string }
type CurrentUser = { id?: string }

function getAccessToken(payload: string | null): string | null {
  if (!payload) return null
  try {
    const parsed = JSON.parse(payload) as UploadClientPayload
    return typeof parsed.accessToken === "string" ? parsed.accessToken : null
  } catch {
    return null
  }
}

export async function POST(request: Request) {
  let body: HandleUploadBody
  try {
    body = (await request.json()) as HandleUploadBody
  } catch {
    return NextResponse.json({ detail: "Invalid upload request." }, { status: 400 })
  }

  try {
    const result = await handleUpload({
      body,
      request,
      onBeforeGenerateToken: async (pathname, clientPayload) => {
        const accessToken = getAccessToken(clientPayload)
        if (!accessToken) throw new Error("Sign in before uploading a resume.")

        const userResponse = await fetch(`${apiOrigin}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${accessToken}` },
          cache: "no-store",
        })
        if (!userResponse.ok) throw new Error("Your session has expired. Sign in again.")

        const user = (await userResponse.json()) as CurrentUser
        if (!user.id) throw new Error("Could not verify the current account.")

        const prefix = `resumes/${user.id}/`
        const filename = pathname.startsWith(prefix) ? pathname.slice(prefix.length) : ""
        if (!/^[0-9a-f-]{36}\.(pdf|docx)$/i.test(filename)) {
          throw new Error("The resume upload path is invalid.")
        }

        return {
          allowedContentTypes,
          maximumSizeInBytes: maxResumeSizeBytes,
          addRandomSuffix: false,
          allowOverwrite: false,
          tokenPayload: JSON.stringify({ userId: user.id }),
        }
      },
    })

    return NextResponse.json(result)
  } catch {
    return NextResponse.json(
      { detail: "Resume upload could not be authorized. Sign in again or try later." },
      { status: 401 },
    )
  }
}
