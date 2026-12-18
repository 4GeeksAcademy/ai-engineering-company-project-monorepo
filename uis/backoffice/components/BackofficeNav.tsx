"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const sections = [
  { href: "/backoffice", label: "Home" },
  { href: "/incidents", label: "Incident Analyzer" },
  { href: "/suppliers", label: "Supplier Directory" },
  { href: "/inventory/products", label: "Inventory" },
  { href: "/talent-pipeline-tracker", label: "Talent Pipeline" },
];

export default function BackofficeNav() {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Backoffice tools"
      className="flex w-full flex-wrap gap-x-4 gap-y-1 text-sm font-medium md:ml-auto md:w-auto"
    >
      {sections.map(({ href, label }) => {
        const current = pathname === href ? "page" : pathname.startsWith(`${href}/`) ? "location" : undefined;
        return (
          <Link
            key={href}
            href={href}
            aria-current={current}
            className={`py-2 text-[var(--color-text)] hover:underline ${
              current ? "font-bold underline underline-offset-4" : ""
            }`}
          >
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
