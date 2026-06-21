import { NextRequest, NextResponse } from "next/server";
import { ApiError, apiFetch } from "@/lib/api";

export async function POST(request: NextRequest) {
  const body = await request.json();

  try {
    const { response, data } = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify(body),
    });

    const nextResponse = NextResponse.json(data, { status: 200 });

    // RELAY Set-Cookie: FastAPI's response carries the access_token and
    // refresh_token cookies (see app/core/cookies.py in the server).
    // fetch()'s Response object exposes multiple Set-Cookie headers via
    // getSetCookie() (Node 18.14+ / undici) — we must copy each one
    // individually onto our own response, or the browser never receives
    // the session cookies and login will appear to succeed but nothing
    // will actually be persisted.
    const setCookieHeaders = response.headers.getSetCookie?.() ?? [];
    for (const cookieString of setCookieHeaders) {
      nextResponse.headers.append("Set-Cookie", cookieString);
    }

    return nextResponse;
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(err.body, { status: err.status });
    }
    return NextResponse.json(
      { detail: "Something went wrong" },
      { status: 500 },
    );
  }
}
