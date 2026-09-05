/**
 * Minimal typed wrapper around the FastAPI backend.
 *
 * Base URL comes from `NEXT_PUBLIC_API_URL` (falls back to the local dev
 * server). Components never call `fetch` directly — they use the functions in
 * `@/lib/api/*` instead.
 *
 * Every request is centrally authenticated here: the `Authorization` header
 * is only ever built from a token that was just validated (browser: Supabase
 * `getUser()` refresh + shape check; server: caller-provided well-formed
 * token). A request is NEVER issued with a missing, empty, `null`/`undefined`
 * or malformed token — if no valid token can be resolved the call fails
 * cleanly on the client with a 401 before any network I/O happens.
 */

import { getBrowserAccessToken } from "@/lib/supabase/browser";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// A Supabase access token is a base64url JWT with exactly three segments.
// Anything else (empty, "undefined", "null", a UUID, a single segment, …)
// must never be sent to the backend.
function isWellFormedAccessToken(token: string | undefined | null): token is string {
  return (
    typeof token === "string" &&
    /^[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)
  );
}

/**
 * Resolve the access token to attach to an authenticated request.
 *
 * - Browser: always fetch a freshly-validated token from the Supabase client
 *   (`getUser()` refreshes stale/expired tokens before returning). A
 *   caller-provided token is deliberately NOT used in the browser, because it
 *   may be stale relative to the current session. If no session exists, fail
 *   clean with 401 — no request is sent.
 * - Server: use the caller-provided token (SSR-time token, refreshed by the
 *   middleware), but only when it is well-formed; otherwise fail clean.
 */
async function resolveAccessToken(provided?: string): Promise<string> {
  if (typeof window !== "undefined") {
    const fresh = await getBrowserAccessToken();
    if (fresh) return fresh;
    throw new ApiError(401, "You are not signed in.");
  }

  if (isWellFormedAccessToken(provided)) {
    return provided;
  }
  throw new ApiError(401, "You are not signed in.");
}

type ApiErrorBody = {
  detail?: string;
};

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`;
    try {
      const body = (await response.json()) as ApiErrorBody;
      if (typeof body.detail === "string" && body.detail !== "") {
        message = body.detail;
      }
    } catch {
      // Non-JSON error body — keep the default message.
    }
    throw new ApiError(response.status, message);
  }
  return (await response.json()) as T;
}

export async function apiGet<T>(path: string, accessToken?: string): Promise<T> {
  const resolvedToken = await resolveAccessToken(accessToken);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "GET",
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${resolvedToken}`,
      },
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "Could not reach the Axiom application server.");
  }

  return handleResponse<T>(response);
}

export async function apiPost<B, T>(
  path: string,
  body: B,
  accessToken?: string
): Promise<T> {
  const resolvedToken = await resolveAccessToken(accessToken);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        Authorization: `Bearer ${resolvedToken}`,
      },
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Could not reach the Axiom application server.");
  }

  return handleResponse<T>(response);
}

