"use client";

import { createBrowserClient } from "@supabase/ssr";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

let client: ReturnType<typeof createBrowserClient> | null = null;

export function isSupabaseConfigured(): boolean {
  return Boolean(supabaseUrl && supabaseAnonKey);
}

export function getSupabaseBrowserClient() {
  if (!supabaseUrl || !supabaseAnonKey) {
    throw new Error(
      "Supabase is not configured. Add NEXT_PUBLIC_SUPABASE_URL and " +
        "NEXT_PUBLIC_SUPABASE_ANON_KEY to your environment."
    );
  }
  if (!client) {
    client = createBrowserClient(supabaseUrl, supabaseAnonKey);
  }
  return client;
}

/**
 * Return the current authenticated session, or `null`.
 *
 * Uses `getUser()` (NOT a bare `getSession()`) as the session check.
 * `getUser()` validates the token against the Supabase Auth server and, when
 * it is stale or expired, refreshes it — so the session returned afterwards
 * carries a current, usable `access_token`. A bare `getSession()` only reads
 * cached session state and silently returns an expired token, which is the
 * source of intermittent 401s: requests fire with a token the backend
 * correctly rejects.
 *
 * Browser-side only. Never returns a token that was not just re-validated.
 */
export async function getCurrentSession() {
  const supabase = getSupabaseBrowserClient();

  try {
    const {
      data: { user },
    } = await supabase.auth.getUser();
    if (!user) return null;

    const {
      data: { session },
    } = await supabase.auth.getSession();
    return session;
  } catch {
    // Session check failed (e.g. Supabase unreachable). Treat as "no usable
    // session" so callers fail cleanly instead of sending an unverified
    // Authorization header.
    return null;
  }
}

/**
 * Return the current valid Supabase access token, or `null` when the user is
 * not (or no longer) authenticated. This is the single source of access
 * tokens for authenticated API calls in the browser.
 */
export async function getBrowserAccessToken(): Promise<string | null> {
  const session = await getCurrentSession();
  return session?.access_token ?? null;
}
