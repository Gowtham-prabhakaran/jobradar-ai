import Link from "next/link";

import { AppNav } from "@/components/features/AppNav";
import { ThemeToggle } from "@/components/features/ThemeToggle";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-20 border-b bg-background/90 backdrop-blur supports-[backdrop-filter]:bg-background/75">
        <div className="mx-auto flex h-14 max-w-3xl items-center justify-between gap-2 px-4">
          <Link
            href="/matches"
            className="rounded-sm text-base font-semibold tracking-tight focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            Job<span className="text-primary">Radar</span>
          </Link>
          <div className="flex items-center gap-1">
            <AppNav />
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-4 pt-6 pb-24">{children}</main>
    </div>
  );
}
