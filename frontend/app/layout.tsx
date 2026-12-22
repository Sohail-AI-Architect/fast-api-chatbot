import type { Metadata } from "next";
import { Inter, Instrument_Serif } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const instrument = Instrument_Serif({
  subsets: ["latin"],
  weight: "400",
  variable: "--font-instrument",
});

export const metadata: Metadata = {
  title: "AetherChat — Intelligent AI Assistant",
  description:
    "AetherChat is a polished AI assistant for clear answers, useful drafts, and everyday thinking. Powered by Google Gemini with an always-available Smart Mode fallback.",
  applicationName: "AetherChat",
  keywords: ["AetherChat", "AI assistant", "chatbot", "FastAPI", "Next.js", "Gemini"],
  openGraph: {
    title: "AetherChat — Intelligent AI Assistant",
    description:
      "Clear answers, polished drafts, and thoughtful explanations in a calm, modern chat experience.",
    siteName: "AetherChat",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${instrument.variable} h-full antialiased`}>
      <body className="min-h-full font-sans">{children}</body>
    </html>
  );
}
