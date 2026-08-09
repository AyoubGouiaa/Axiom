import { redirect } from "next/navigation";
import { getServerSupabaseClient } from "@/lib/supabase/server";
import { getMe, type AxiomUserProfile } from "@/lib/api/auth";

/**
 * Server-side guard for protected pages.
 *
 * Reads the session cookie, then proves the identity end-to-end by sending the
 * access token to FastAPI (`GET /api/v1/auth/me`). The FastAPI call is the
 * authoritative check — a missing, expired, or unverifiable session redirects
 * to `/auth`. Returns the Axiom application user on success.
 */
export async function requireUser(): Promise<AxiomUserProfile> {
  const supabase = await getServerSupabaseClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();

  if (!session?.access_token) {
    redirect("/auth");
  }

  try {
    return await getMe(session.access_token);
  } catch {
    redirect("/auth");
  }
}
