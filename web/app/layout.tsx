import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Terminal Poker — play Hold'em in your terminal, advised by fetch.ai",
  description:
    "Install with pip and play No-Limit Texas Hold'em in your terminal. A real fetch.ai uAgent gives you live +EV advice for real online games.",
  openGraph: {
    title: "Terminal Poker",
    description:
      "Play Texas Hold'em in your terminal. A real fetch.ai uAgent advises your real games.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
