import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LinguaOS — Hôm nay ai học?",
  description: "Nền tảng học tiếng Anh gia đình kết hợp Loa AI & Lộ trình Four Strands + FSRS",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body className="min-h-screen bg-canvas text-ink antialiased">{children}</body>
    </html>
  );
}
