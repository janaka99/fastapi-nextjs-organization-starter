//  Only use server side

import { cookies } from "next/headers";

const API_BASE_URL = process.env.INTERNAL_API_URL ?? "http://server:8000";

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? String((body as { detail: unknown }).detail)
        : "Request failed";
    super(detail);
    this.status = status;
    this.body = body;
  }
}

/**
 * Calls FastAPI, forwarding the current request's cookies. Returns the
 * raw Response so callers can inspect headers (needed for relaying
 * Set-Cookie) as well as the parsed body.
 */
export async function apiFetch(
  path: string,
  options: RequestInit = {},
): Promise<{ response: Response; data: any }> {
  const cookieStore = await cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(cookieHeader ? { Cookie: cookieHeader } : {}),
      ...(options.headers ?? {}),
    },
    // Never cache auth-sensitive calls.
    cache: "no-store",
  });

  let data: any = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, data);
  }

  return { response, data };
}

/** Convenience wrapper for the common case: just want the parsed body. */
export async function apiGet<T = any>(path: string): Promise<T> {
  const { data } = await apiFetch(path, { method: "GET" });
  return data as T;
}

export async function apiPost<T = any>(
  path: string,
  body?: unknown,
): Promise<T> {
  const { data } = await apiFetch(path, {
    method: "POST",
    body: body ? JSON.stringify(body) : undefined,
  });
  return data as T;
}
