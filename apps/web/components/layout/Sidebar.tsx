"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: "📊" },
  { href: "/meals", label: "Meals", icon: "🍽️" },
  { href: "/groceries", label: "Groceries", icon: "🛒" },
  { href: "/analytics", label: "Analytics", icon: "📈" },
  { href: "/profile", label: "Profile", icon: "👤" },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="flex flex-col w-56 min-h-screen bg-white border-r border-gray-200 px-4 py-6">
      <div className="mb-8">
        <span className="text-xl font-bold text-green-600">🥗 EatSync</span>
      </div>
      <nav className="flex flex-col gap-1">
        {NAV.map(({ href, label, icon }) => (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
              pathname === href
                ? "bg-green-50 text-green-700"
                : "text-gray-600 hover:bg-gray-50"
            )}
          >
            <span>{icon}</span>
            {label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}
