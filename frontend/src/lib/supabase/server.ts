import { cookies } from "next/headers";
import { createServerClient } from "@supabase/ssr";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

/**
 * Supabase client for Server Components / Server Actions.
 *
 * Reads the session from cookies (managed by `@supabase/ssr`). Writes are a
 * no-op during Server Component render — the proxy refreshes tokens on every
 * request, so cookies are already fresh before pages run. This module must
 * only ever be imported from server code.
 */
export async function getServerSupabaseClient() {
  if (!supabaseUrl || !supabaseAnonKey) {
    throw new Error(
      "Supabase is not configured. Add NEXT_PUBLIC_SUPABASE_URL and " +
        "NEXT_PUBLIC_SUPABASE_ANON_KEY to your environment."
    );
  }

  const cookieStore = await cookies();

  return createServerClient(supabaseUrl, supabaseAnonKey, {
    cookies: {
      getAll() {
        return cookieStore.getAll();
      },
      setAll(cookiesToSet) {
        try {
          cookiesToSet.forEach(({ name, value, options }) =>
            cookieStore.set(name, value, options)
          );
        } catch {
          // Called from a Server Component, where cookie writes are not
          // allowed. Safe to ignore: the proxy refreshes sessions.
        }
      },
    },
  });
}

/**
 * Return the current session's Supabase access token, or `null` when there
 * is no session.
 *
 * The proxy refreshes expired access tokens before Server Components render,
 * so the token read here is normally fresh. Server-only.
 */
export async function getServerAccessToken(): Promise<string | null> {
  const supabase = await getServerSupabaseClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();
  return session?.access_token ?? null;
}
