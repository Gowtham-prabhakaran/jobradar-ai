import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { parseEnv } from "node:util";

import { updateInitialEnv } from "@next/env";
import type { NextConfig } from "next";

// DECISION: the repo-root .env is the single source of secrets for the pipeline and the web app,
// so they are never copied into web/.env.local. Variables already set (Vercel, CI, web/.env*)
// win. updateInitialEnv makes the values survive Next's env reloads in dev; loadEnvConfig can't
// be used for this because it caches the first directory it loads (web/).
const rootEnv = path.resolve(__dirname, "..", ".env");
if (existsSync(rootEnv)) {
  const parsed = parseEnv(readFileSync(rootEnv, "utf8"));
  const missing = Object.fromEntries(
    Object.entries(parsed).filter(([key, value]) => value && process.env[key] === undefined),
  ) as Record<string, string>;
  Object.assign(process.env, missing);
  updateInitialEnv(missing);
}

const nextConfig: NextConfig = {};

export default nextConfig;
