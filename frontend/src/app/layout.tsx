import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./road-movie.css";
import "./roadbook.css";

export const metadata: Metadata = {
  manifest: "/manifest.webmanifest",
  title: "旅程编辑部 · 旅行手帖",
  description: "把目的地、时间边界和固定安排编成一份看得懂、能调整的旅行路线。",
};

export default function RootLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
