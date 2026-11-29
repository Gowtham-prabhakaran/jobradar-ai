import Link from "next/link";

export default function MatchNotFound() {
  return (
    <div className="mx-auto max-w-3xl py-16 text-center">
      <h1 className="text-xl font-semibold">This match doesn&apos;t exist</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        It may have been removed by the 60-day clean-up, or the link is wrong.
      </p>
      <Link href="/matches" className="mt-4 inline-block text-sm text-primary hover:underline">
        Back to matches
      </Link>
    </div>
  );
}
