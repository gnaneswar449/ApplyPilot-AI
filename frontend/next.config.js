/** @type {import('next').NextConfig} */
if (process.env.VERCEL === "1") {
  if (!process.env.NEXT_PUBLIC_API_URL?.startsWith("https://")) {
    throw new Error("Set NEXT_PUBLIC_API_URL to the deployed HTTPS API origin in Vercel.")
  }
  if (process.env.NEXT_PUBLIC_RESUME_UPLOAD_MODE !== "vercel_blob") {
    throw new Error("Set NEXT_PUBLIC_RESUME_UPLOAD_MODE=vercel_blob for Vercel deployments.")
  }
}

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  turbopack: {
    root: process.cwd(),
  },
}

module.exports = nextConfig
