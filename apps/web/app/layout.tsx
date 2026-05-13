import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "EatSync",
    template: "%s | EatSync",
  },
  description:
    "WhatsApp-first AI nutrition platform. Track meals, plan groceries, and stay accountable — all through WhatsApp.",
  keywords: ["nutrition", "meal tracking", "AI", "WhatsApp", "health", "diet"],
  openGraph: {
    title: "EatSync",
    description: "Health that keeps up with your life",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <body className="min-h-screen bg-background antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
