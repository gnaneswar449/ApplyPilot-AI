import { createHash, timingSafeEqual } from "node:crypto"
import { BlobNotFoundError, del, get, head } from "@vercel/blob"
import { NextResponse } from "next/server"

export const runtime = "nodejs"
export const maxDuration = 60

const maxRangeBytes = 4 * 1024 * 1024
const uuidPattern = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
const pathnamePattern = new RegExp(`^resumes/(${uuidPattern})/(${uuidPattern})\\.(pdf|docx)$`, "i")

function hasValidSecret(request: Request): boolean {
  const expected = process.env.BLOB_PROXY_SECRET
  const supplied = request.headers.get("x-applypilot-proxy-secret")
  if (!expected || expected.length < 32 || !supplied) return false

  const expectedDigest = createHash("sha256").update(expected).digest()
  const suppliedDigest = createHash("sha256").update(supplied).digest()
  return timingSafeEqual(expectedDigest, suppliedDigest)
}

function authorizedPath(request: Request): string | null {
  if (!hasValidSecret(request)) return null

  const userId = request.headers.get("x-applypilot-user-id")?.toLowerCase()
  const pathname = new URL(request.url).searchParams.get("pathname")
  if (!userId || !new RegExp(`^${uuidPattern}$`, "i").test(userId) || !pathname) return null

  const match = pathnamePattern.exec(pathname)
  if (!match || match[1].toLowerCase() !== userId) return null
  return pathname
}

function denied() {
  return NextResponse.json({ detail: "Forbidden" }, { status: 403 })
}

export async function HEAD(request: Request) {
  const pathname = authorizedPath(request)
  if (!pathname) return denied()

  try {
    const metadata = await head(pathname)
    return new Response(null, {
      status: 200,
      headers: {
        "Content-Length": String(metadata.size),
        "X-ApplyPilot-File-Size": String(metadata.size),
        "Content-Type": metadata.contentType,
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    })
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof BlobNotFoundError ? "Resume not found" : "Private storage unavailable" },
      { status: error instanceof BlobNotFoundError ? 404 : 502 },
    )
  }
}

export async function GET(request: Request) {
  const pathname = authorizedPath(request)
  if (!pathname) return denied()

  const requestedRange = request.headers.get("range")
  const rangeMatch = requestedRange?.match(/^bytes=(\d+)-(\d+)$/)
  if (!rangeMatch) return NextResponse.json({ detail: "A bounded byte range is required" }, { status: 416 })

  const start = Number(rangeMatch[1])
  const end = Number(rangeMatch[2])
  if (
    !Number.isSafeInteger(start)
    || !Number.isSafeInteger(end)
    || start < 0
    || end < start
    || end - start + 1 > maxRangeBytes
  ) {
    return NextResponse.json({ detail: "Invalid byte range" }, { status: 416 })
  }

  try {
    const blob = await get(pathname, { access: "private", headers: { Range: `bytes=${start}-${end}` } })
    if (!blob) return NextResponse.json({ detail: "Resume not found" }, { status: 404 })

    const contentRange = blob.headers.get("content-range")
    const contentRangeMatch = contentRange?.match(/^bytes (\d+)-(\d+)\/(\d+)$/)
    if (
      !contentRange
      ||
      !contentRangeMatch
      || Number(contentRangeMatch[1]) !== start
      || Number(contentRangeMatch[2]) !== end
    ) {
      return NextResponse.json({ detail: "Private storage returned an invalid byte range" }, { status: 502 })
    }

    return new Response(blob.stream, {
      status: 206,
      headers: {
        "Content-Length": blob.headers.get("content-length") ?? String(end - start + 1),
        "Content-Range": contentRange,
        "Content-Type": blob.blob.contentType ?? "application/octet-stream",
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    })
  } catch {
    return NextResponse.json({ detail: "Private storage unavailable" }, { status: 502 })
  }
}

export async function DELETE(request: Request) {
  const pathname = authorizedPath(request)
  if (!pathname) return denied()

  try {
    await del(pathname)
    return new Response(null, { status: 204 })
  } catch {
    return NextResponse.json({ detail: "Private storage unavailable" }, { status: 502 })
  }
}
