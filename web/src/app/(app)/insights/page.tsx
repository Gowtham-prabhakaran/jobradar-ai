import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Insights" };

export default function InsightsPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Insights</h1>
      <p className="mt-3 max-w-prose text-muted-foreground">
        This page will show which skills your strongest matches ask for most, and how your match
        count changes week by week. It needs a few days of ranked matches first.
      </p>
      <Link href="/matches" className="mt-4 inline-block text-sm text-primary hover:underline">
        Review your matches
      </Link>
    </>
  );
}
