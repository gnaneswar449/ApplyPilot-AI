import type { Metadata } from "next"
import { Inter } from "next/font/google"
import "./globals.css"
import { AppFrame } from "@/components/layout/app-frame"

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" })

export const metadata: Metadata = {
  title: "ApplyPilot AI",
  description: "Automated Job Discovery, Resume Intelligence & Application Agent",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="min-h-full">
      <body className={`${inter.variable} min-h-full bg-background font-sans antialiased`}>
        <AppFrame>{children}</AppFrame>
      </body>
    </html>
  )
}
