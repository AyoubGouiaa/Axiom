/**
 * Minimal typed wrapper around the FastAPI backend.
 *
 * Base URL comes from `NEXT_PUBLIC_API_URL` (falls back to the local dev
 * server). Components never call `fetch` directly — they use the functions in
 * `@/lib/api/*` instead.
 */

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
  const url = `${API_BASE_URL}${path}`;
  console.log("[apiGet] URL:", url, "hasToken:", !!accessToken);
  let response: Response;
  try {
    response = await fetch(url, {
      method: "GET",
      headers: {
        Accept: "application/json",
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      cache: "no-store",
    });
  } catch (e) {
    console.log("[apiGet] FETCH FAILED:", e);
    throw new ApiError(0, "Could not reach the Axiom application server.");
  }

  console.log("[apiGet] response.status:", response.status);
  return handleResponse<T>(response);
}

export async function apiPost<B, T>(
  path: string,
  body: B,
  accessToken?: string
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Could not reach the Axiom application server.");
  }

  return handleResponse<T>(response);
}

