import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { parseEnv } from "node:util";

import { updateInitialEnv } from "@next/env";
import type { NextConfig } from "next";

// DECISION: the repo-root .env is the single source of secrets for local development (never
// copied into web/.env.local). When the file exists its non-empty values WIN over inherited
// environment variables: a stale GEMINI_API_KEY inherited from the OS once silently replaced the
// working key (403s). Vercel/CI have no .env file, so their configured variables are untouched.
// updateInitialEnv makes the values survive Next's env reloads in dev; loadEnvConfig can't be used
// because it caches the first directory it loads (web/).
const rootEnv = path.resolve(__dirname, "..", ".env");
if (existsSync(rootEnv)) {
  const parsed = parseEnv(readFileSync(rootEnv, "utf8"));
  const values = Object.fromEntries(
    Object.entries(parsed).filter(([, value]) => value),
  ) as Record<string, string>;
  Object.assign(process.env, values);
  updateInitialEnv(values);
}

const nextConfig: NextConfig = {};

export default nextConfig;
