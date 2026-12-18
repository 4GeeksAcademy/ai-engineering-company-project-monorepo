"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const inventorySections = [
  { href: "/inventory/products", label: "Medical Supplies" },
  { href: "/inventory/orders/inbound", label: "Receive Delivery" },
  { href: "/inventory/orders/outbound", label: "Record Consumption" },
  { href: "/inventory/orders", label: "Movement History" },
];

export default function InventoryLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold">Inventory Management</h1>
        <p className="text-sm text-[var(--color-text-muted)] mt-1">
          Track medical supplies, receive deliveries, record consumption, and view movement history.
        </p>
      </div>

      {/* Sub-navigation */}
      <nav aria-label="Inventory sections" className="flex flex-wrap gap-1 border-b border-[var(--color-border)] pb-0">
        {inventorySections.map(({ href, label }) => {
          const current = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              aria-current={current ? "page" : undefined}
              className={`rounded-t-md px-4 py-2 text-sm font-medium no-underline transition ${
                current
                  ? "border border-b-0 border-[var(--color-border)] bg-[var(--color-card)] text-[var(--color-text)]"
                  : "text-[var(--color-text-muted)] hover:text-[var(--color-text)] hover:bg-[var(--color-border)]"
              }`}
            >
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Page content */}
      <div>{children}</div>
    </div>
  );
}