import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HealthCore — Incident File Analyzer",
  description:
    "Upload patient incident CSV files for analysis and download results.",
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
          <div className="max-w-5xl mx-auto flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-[var(--color-primary)] flex items-center justify-center text-white font-bold text-sm">
              HC
            </div>
            <h1 className="text-lg font-semibold">
              HealthCore Digital
            </h1>
            <nav aria-label="Backoffice tools" className="ml-auto flex gap-4 text-sm font-medium">
              <a className="hover:underline" href="/">Incident Analyzer</a>
              <a className="hover:underline" href="/supplier-directory.html">Supplier Directory</a>
            </nav>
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