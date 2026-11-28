import type { Metadata } from "next";

import { safeNextPath } from "@/lib/auth/allowed";

import { LoginForm } from "./LoginForm";

export const metadata: Metadata = { title: "Sign in" };

type Props = { searchParams: Promise<{ next?: string }> };

export default async function LoginPage({ searchParams }: Props) {
  const { next } = await searchParams;
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-4 py-12">
      <p className="text-lg font-semibold tracking-tight">
        Job<span className="text-primary">Radar</span>
      </p>
      <h1 className="mt-6 text-2xl font-semibold tracking-tight">Sign in</h1>
      <LoginForm next={safeNextPath(next)} />
    </main>
  );
}
