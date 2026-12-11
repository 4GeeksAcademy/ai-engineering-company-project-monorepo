import type { Metadata } from "next";
import BackofficeNav from "../components/BackofficeNav";
import "./globals.css";

export const metadata: Metadata = {
  title: "HealthCore Digital Backoffice",
  description:
    "Internal tools for incident analysis, supplier management, and talent pipeline tracking.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col">
        <header className="border-b border-[var(--color-border)] bg-[var(--color-card)] px-6 py-4 shadow-sm">
          <div className="max-w-5xl mx-auto flex flex-wrap items-center gap-3">
            <a
              href="/backoffice"
              className="w-8 h-8 rounded-lg bg-[var(--color-primary)] flex items-center justify-center text-white font-bold text-sm no-underline"
            >
              HC
            </a>
            <a href="/backoffice" className="text-lg font-semibold no-underline">
              HealthCore Digital
            </a>
            <BackofficeNav />
          </div>
        </header>
        <main className="flex-1 max-w-5xl mx-auto w-full px-4 py-8">
          {children}
        </main>
        <footer className="text-center text-sm text-[var(--color-text-muted)] py-4 border-t border-[var(--color-border)]">
          HealthCore Digital &copy; {new Date().getFullYear()}
        </footer>
      </body>
    </html>
  );
}