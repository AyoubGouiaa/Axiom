import { apiGet, apiPost } from "./client";

/**
 * A project as returned by FastAPI `GET /api/v1/projects` and
 * `POST /api/v1/projects`. Mirrors the backend `ProjectRead` schema.
 */
export type ProjectRead = {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

/**
 * Create a new project from a raw idea string.
 *
 * Sends the idea as `title` in the request body. The backend derives the
 * actual project title (truncating if needed) and sets `user_id` from the
 * verified JWT — the frontend never supplies a user ID.
 */
export function createProject(
  idea: string,
  accessToken: string
): Promise<ProjectRead> {
  return apiPost<{ title: string }, ProjectRead>(
    "/api/v1/projects",
    { title: idea },
    accessToken
  );
}

/**
 * Fetch the authenticated user's projects, most-recent first.
 *
 * The backend filters by the JWT-derived user ID — no user ID is sent in
 * the query string.
 */
export function getProjects(accessToken: string): Promise<ProjectRead[]> {
  return apiGet<ProjectRead[]>("/api/v1/projects", accessToken);
}
