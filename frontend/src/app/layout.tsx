import type { Metadata } from "next";
import { IBM_Plex_Sans } from "next/font/google";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

const plex = IBM_Plex_Sans({
  variable: "--font-plex",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

export const metadata: Metadata = {
  title: "Crime Intelligence",
  description: "Analyse statistique d'incidents, présentée sous forme agrégée.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr" className={`${plex.variable} antialiased`}>
      <body className="min-h-dvh">
        <div className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
          <SiteHeader />
          <main className="space-y-10">{children}</main>
        </div>
      </body>
    </html>
  );
}
