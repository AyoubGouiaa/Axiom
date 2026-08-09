import { apiGet } from "./client";

/**
 * The authenticated Axiom application user, as returned by FastAPI
 * `GET /api/v1/auth/me`. The JWT is the source of identity; FastAPI resolves
 * it to this profile from `public.users`.
 */
export type AxiomUserProfile = {
  id: string;
  full_name: string;
  created_at: string;
  updated_at: string;
};

/**
 * Bridge between the Supabase session and the Axiom application user.
 *
 * Sends the Supabase access token to FastAPI, which verifies the JWT and
 * returns the user profile. Throws `ApiError` if the token is rejected or the
 * backend is unreachable.
 */
export function getMe(accessToken: string): Promise<AxiomUserProfile> {
  return apiGet<AxiomUserProfile>("/api/v1/auth/me", accessToken);
}
